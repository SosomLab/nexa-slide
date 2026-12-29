/* nexa-slide 영어 표시 사전 - 이 파일의 글만 고치면 화면에 반영된다(엔진 코드 수정 불필요). 구조는 docs/dev/i18n.md.
   dict: 한국어 원문(키) → 영어. 키는 화면에 보이는 텍스트 노드·placeholder·title 과 글자 그대로 같아야 한다(앞뒤 공백 제외).
   patterns: 변수가 든 문구 - [정규식, 바꿀 글]. 바꿀 글은 "$1" 같은 그룹 참조 문자열이거나 (m, a, b) => "…" 함수. 함수 안에서 t(글) 로 다른 글을 다시 번역할 수 있다.
   같은 언어를 여러 파일로 나눠도 된다(예: en.review.js 가 dict 에 항목을 더한다) - 먼저 읽힌 파일이 먼저 맞는다(patterns 는 앞에 둔 것이 우선). */
(function () {
  const L = (window.NEXA_LOCALES = window.NEXA_LOCALES || {});
  const en = (L.en = L.en || { name: "English", dict: {}, patterns: [] });
  const t = (s) => (window.I18N ? window.I18N.t(s) : s);
  Object.assign(en.dict, {
    // ---- 0.22.26 회사 템플릿 만들기 마법사(시작 페이지 - 색 5개·로고·글꼴 → 작업 공간 templates/<이름>/)
    "＋ 회사 템플릿 만들기": "+ Company template", "색 5개 · 로고 PNG · 글꼴": "5 colors · PNG logo · font", "회사 템플릿 만들기": "Create a company template",
    "회사 색과 로고로 템플릿을 만들어 작업 공간": "Build a template from your company colors and logo in the workspace's", "에 둡니다(기반 템플릿의 색만 바꿈 - 엔진에는 아무것도 넣지 않습니다).": "folder (only the base template's colors change - nothing is added to the engine).",
    "기반 템플릿의": "Only the base template's", "색만": "colors", "회사 색으로 바꿉니다 - 글자 크기·검사 기준·레이아웃은 기반 템플릿 그대로. 만든 템플릿은 작업 공간의": "are replaced with your company colors - font sizes, check thresholds and layouts stay as in the base template. The template lives only in the workspace's",
    "에만 있고 엔진에는 아무것도 넣지 않습니다.": "- nothing is added to the engine.", "기반 템플릿": "Base template", "색 5개": "5 colors",
    "나머지 역할 색(container · on-색 · 바탕 단계 · 3부)은 이 다섯에서 파생합니다 - 아래 \"고급\"에서 하나씩 고칠 수 있습니다.": "The other role colors (containers, on-colors, surface steps, part 3) are derived from these five - adjust them one by one under \"Advanced\".",
    "로고 (PNG)": "Logo (PNG)", "로 저장됩니다(머리 오른쪽·표지). 가로세로 비율은 PNG 머리에서 읽습니다.": "(header right · cover). The aspect ratio is read from the PNG header.",
    "회사 · 제품 이름 (로고 대체 글자)": "Company / product name (logo alt text)", "예: ACME": "e.g. ACME",
    "회사 서체 파일은 작업 공간 fonts/ 폴더에 두고, 세트는 nexa-slide.json 의 fontPresets 에 적습니다 (엔진에 글꼴 파일을 넣지 않습니다).": "Company font files go in the workspace fonts/ folder and the set is written to fontPresets in nexa-slide.json (no font files are added to the engine).",
    "글꼴 이름 (파일의 패밀리 이름)": "Font name (family name in the file)", "예: Corp Sans": "e.g. Corp Sans", "세트 이름 (비우면 템플릿 이름)": "Set name (template name if empty)", "예: corp": "e.g. corp",
    "보통 굵기 파일 (.ttf · .otf)": "Regular weight file (.ttf · .otf)", "굵은 글꼴 파일 (선택)": "Bold file (optional)", "템플릿 이름 · 표시 이름": "Template name · display name",
    "영문 · 숫자 · - · _ (예: acme)": "letters · digits · - · _ (e.g. acme)", "표시 이름 (예: ACME 회사 템플릿)": "Display name (e.g. ACME company template)", "적용할 작업 공간": "Workspace to apply to",
    "적용할 작업 공간이 없습니다 - 먼저 작업 공간을 만들거나 열어 두세요. 새로 만들기 ①의 \"＋ 회사 템플릿 만들기\"로는 작업 공간과 함께 만들 수 있습니다.": "No workspace to apply to - create or open one first. \"+ Company template\" in step ① of New slides creates it together with the workspace.",
    "고급 - 파생 색 하나씩 고치기": "Advanced - adjust derived colors", "다시 파생": "Re-derive", "주색 (제목 띠 · 강조)": "Primary (title band · emphasis)", "바탕": "Background", "본문 글자": "Body text",
    "보조색 1 (1부 · 차트)": "Accent 1 (part 1 · charts)", "보조색 2 (2부 · 차트)": "Accent 2 (part 2 · charts)",
    "만들기를 누르면 새 슬라이드 만들기 ①에 이 템플릿이 골라지고, 작업 공간을 만들 때 함께 만들어집니다.": "Create selects this template in step ① of New slides; it is created together with the workspace.",
    "기반 템플릿 미리 보기를 만드는 중... (템플릿마다 처음 한 번은 빌드합니다)": "Building the base template preview... (built once per template)", "기반 템플릿 기본": "Base template default", "전용 글꼴 파일 올리기 (fonts/)": "Upload company font files (fonts/)",
    "색을 계산하지 못했습니다": "Could not derive the colors", "대비 경고": "Contrast warning", "- 글자/바탕 대비가 4.5:1 (WCAG AA 본문) 에 못 미칩니다:": "- text/background contrast is below 4.5:1 (WCAG AA body text):", "- 색을 바꾸거나 \"고급\"에서 고치세요.": "- change the colors or fix them under \"Advanced\".",
    "로고는 PNG 파일만 됩니다 (가로세로 비율을 PNG 머리에서 읽습니다)": "The logo must be a PNG file (the aspect ratio is read from the PNG header)", "템플릿 이름은 영문·숫자·-·_ 로 1~40자 (영문·숫자로 시작)": "Template name: letters, digits, - and _ (1-40 chars, starting with a letter or digit)",
    "엔진 템플릿과 같은 이름은 쓸 수 없습니다:": "Cannot use the name of an engine template:", "색을 아직 계산하지 못했습니다 - 잠시 뒤 다시": "Colors not derived yet - try again in a moment", "전용 글꼴은 글꼴 이름과 파일(regular)을 올립니다": "A company font needs a font name and the regular file",
    "회사 템플릿을 골랐습니다 - [만들고 Studio 열기]를 누르면 작업 공간과 함께 만들어집니다": "Company template selected - [Create and open Studio] creates it together with the workspace", "회사 템플릿을 만드는 중...": "Creating the company template...",
    "템플릿을 만들고 이 작업 공간의 템플릿으로 골랐습니다.": "template created and selected for this workspace.", "만든 파일:": "Files written:", "지금 다시 시작": "Restart now",
    "작업 공간 서버를 끄고 다시 띄웁니다 - 열려 있는 편집기는 새로 고칩니다.": "Stops and restarts the workspace server - reload any open editor.", "이 페이지를 내주는 서버 자신이라 여기서는 다시 시작하지 못합니다 - 터미널에서": "This is the server serving this page, so it cannot restart itself here - in a terminal run",
    "작업 공간 서버를 다시 시작하는 중...": "Restarting the workspace server...", "다시 시작하지 못했습니다": "Could not restart", "작업 공간 서버를 다시 시작했습니다": "Workspace server restarted",
    // ---- 튜토리얼 "최근 추가된 기능" 0.22.13 항목(페이지 영역이지만 함께 추가 - en.pages.js 에 같은 키를 두지 않는다)
    "PowerPoint 기능 보강": "PowerPoint feature upgrades", ": 글 안에 ": ": inline ", " 첨자 · ": " scripts · ", " 글자 링크, 숨김 슬라이드·구분(섹션), 도형 테두리 점선, 액자 색, 표 셀별 채움·테두리·격자, 차트에 누적 가로·100% 누적·콤보(막대+선, 보조 축)·축 제목·숫자 형식 - 모두 PPTX 로 그대로 나갑니다.": " text links, hidden slides and sections, dashed shape borders, frame color, per-cell table fills, borders and grids, and charts with stacked bar, 100% stacked, combo (bar + line, secondary axis), axis titles and number formats - all exported to PPTX as is.",
    // ---- 0.22.21 노트 패널 재배치
    "지우기": "Clear", "비어 있음": "empty", "노트를 비웠습니다 (Ctrl+Z 로 되돌리기)": "Notes cleared (Ctrl+Z to undo)", "이 슬라이드의 노트를 비웁니다 (Ctrl+Z 로 되돌리기)": "Clear this slide's notes (Ctrl+Z to undo)",
    "이 슬라이드에서 말할 내용 - PPTX 노트·발표자 보기에 들어간다": "What to say on this slide - goes into PPTX notes and presenter view",
    "PPTX 로 내보내면 슬라이드 노트로, 발표자 보기(F5 → 발표자)에서는 아래 글로 보인다": "Exported as slide notes in PPTX; shown below the slide in presenter view (F5 → presenter)",
    // ---- 0.22.19 표 오른쪽 클릭 메뉴·띠 끌어 행/열 옮기기
    "행 위에 삽입": "Insert row above", "행 아래에 삽입": "Insert row below", "열 왼쪽에 삽입": "Insert column left", "열 오른쪽에 삽입": "Insert column right",
    "셀 서식 지우기": "Clear cell formatting", "셀 복사": "Copy cells", "셀에 붙여넣기": "Paste into cells", "고른 셀을 복사했습니다": "Copied the selected cells", "셀에 붙였습니다": "Pasted into cells", "셀 잘라내기": "Cut cells", "잠긴 표의 칸은 잘라낼 수 없습니다": "Cells of a locked table cannot be cut", "표가 너무 커서 들어가는 만큼만 붙였습니다": "The table is too large - pasted what fits", "셀에 붙였습니다 - 모자란 행 · 열을 늘렸습니다": "Pasted into cells - added the missing rows and columns", "표가 작아 표 안에 들어가는 만큼만 붙였습니다": "The table is smaller - pasted only what fits", "클립보드에 쓰지 못했습니다(브라우저 권한)": "Could not write to the clipboard (browser permission)", "클립보드를 읽지 못했습니다(브라우저 권한)": "Could not read the clipboard (browser permission)", "셀 글 편집": "Edit cell text", "행 전체 선택": "Select whole row", "열 전체 선택": "Select whole column", "표 전체 선택": "Select whole table",
    "↕ 행 높이를 글에 맞춤": "↕ Fit row heights to text", "열 너비 고르게": "Distribute columns evenly", "행 높이 고르게": "Distribute rows evenly",
    "열 너비를 고르게 했습니다 (Ctrl+Z 로 되돌리기)": "Columns distributed evenly (Ctrl+Z to undo)", "행 높이를 고르게 했습니다 (Ctrl+Z 로 되돌리기)": "Rows distributed evenly (Ctrl+Z to undo)",
"셀 서식을 지웠습니다(글은 그대로)": "Cell formatting cleared (text kept)",
    // ---- 0.22.18 표 P3·그림 톤·도형 효과
    "끌어서 표 이동 (표 안은 셀 선택 · Alt+끌기도 이동)": "Drag to move the table (inside = cell selection · Alt+drag also moves)", "끌어서 표 이동": "Drag to move the table", "끌어서 열 폭 조절": "Drag to resize column", "끌어서 행 높이 조절": "Drag to resize row",
    "↕ 글에 맞춤": "↕ Fit to text", "글 양에 맞춰 행 높이를 다시 나눈다(표 높이도 바뀜)": "Re-divide row heights by text amount (table height changes too)", "열·행 경계를 끌어 폭·높이 조절": "Drag column/row borders to resize", "행 높이를 글에 맞춤": "Fit row heights to text",
    "줄무늬": "Banding", "한 줄 걸러": "Every other row", "톤": "Tone", "원본": "Original", "흑백": "Grayscale", "흐리게": "Blur", "어둡게": "Darken", "세피아": "Sepia", "빛": "Glow", "빛 색": "Glow color",
    "클릭 = 셀 · 끌기/Shift = 범위 · Ctrl = 더하기 · 두 번 클릭 = 셀 글 편집 · Tab = 다음 셀 · Delete = 비우기 · Esc = 셀 선택 해제. 표 이동은 바깥 점선 띠·✥ 손잡이·Alt+끌기, 위·왼쪽 띠는 열·행 선택, 경계를 끌면 폭·높이. 렌더 표에 글자 서식을 넣으면 표 객체로 바뀝니다.": "Click = cell · drag/Shift = range · Ctrl = add · double-click = edit cell · Tab = next cell · Delete = clear · Esc = clear selection. Move the table with the outer dotted band, the ✥ grip or Alt+drag; top/left strips select columns/rows; drag borders to resize. Text formatting on a rendered table converts it to a table object.",
    // ---- 0.22.17 표 객체·셀 선택
    "표 객체": "Table object", "표 객체로 변환": "Convert to table object", "렌더 표로 변환": "Convert to rendered table", "⇄ 표 객체로 변환": "⇄ Convert to table object", "⇄ 렌더 표로 변환": "⇄ Convert to rendered table", "⇄ 객체": "⇄ Object", "⇄ 렌더": "⇄ Rendered",
    "표 객체로 - 셀마다 서식(색·굵게·크기·세로·여백·테두리)을 가질 수 있고 글·채움·병합은 그대로": "To table object - each cell can carry formatting (color, bold, size, vertical, padding, borders); text, fills and merges are kept",
    "렌더 표로 - 셀·행 단위 글자 서식은 버린다": "To rendered table - per-cell and per-row text formatting is dropped", "표 안을 다시 누르면 셀 선택": "Click inside the table again to select cells", "표 안을 눌러 셀을 고르면 셀 서식을 넣을 수 있다": "Click inside the table to pick cells and format them",
    "표 객체로 변환 - 셀마다 서식(색·굵게·크기·세로·여백·테두리)을 가질 수 있다": "Convert to table object - each cell can carry formatting", "렌더 표로 변환 - 셀·행 단위 글자 서식은 버린다": "Convert to rendered table - per-cell text formatting is dropped",
    "셀 채우기": "Cell fill", "셀 글자색": "Cell text color", "셀 테두리 ▾": "Cell borders ▾", "병합 / 풀기": "Merge / unmerge", "고른 셀 아래에 행": "Row below selected cells", "고른 행 지우기": "Delete selected rows", "고른 셀 오른쪽에 열": "Column right of selected cells", "고른 열 지우기": "Delete selected columns", "셀 선택 해제 (Esc)": "Clear cell selection (Esc)",
    "셀 글자 크기(px) - 비우면 표 기본": "Cell font size (px) - empty = table default", "셀 테두리 - 고른 셀에": "Cell borders - selected cells", "선 모양": "Line style", "선 적용 - 고른 범위에": "Apply line - selected range", "바깥": "Outside", "안쪽": "Inside", "모두": "All", "선 굵기(px)": "Line width (px)", "선 굵기(pt)": "Line width (pt)", "선 종류": "Line type", "모든 변": "All sides", "위·아래": "Top · bottom", "왼쪽·오른쪽": "Left · right", "굵은 선(2px) 위": "Thick (2px) top", "테두리 지우기": "Clear borders",
    // ---- PG-134 ④ 표 칸 나누기 · 행 정렬(슬라이드 · 페이지 같은 문구)
    "칸 나누기…": "Split cells…", "오른쪽 칸과 합치기": "Merge with right cell", "아래 칸과 합치기": "Merge with cell below", "고른 칸 합치기": "Merge selected cells", "병합 풀기": "Unmerge cells", "직사각형으로 고른 칸만 합칠 수 있습니다": "Only a rectangular selection can be merged", "합칠 칸을 둘 이상 고릅니다": "Select two or more cells to merge", "칸 나누기 - 열 수 × 행 수": "Split cells - columns × rows", "칸 나누기": "Split cells", "나누기": "Split",
    "이 열로 정렬 - 오름차순": "Sort by this column - ascending", "이 열로 정렬 - 내림차순": "Sort by this column - descending",
    "칸 하나를 고른 뒤에 나눕니다": "Select a single cell to split", "열 수 × 행 수 꼴로 적어 주세요(예: 2×1)": "Enter columns × rows (e.g. 2×1)",
    "합친 칸이 있는 표는 정렬할 수 없습니다(먼저 칸을 나눕니다)": "Tables with merged cells cannot be sorted (split the cells first)", "이미 그 차례입니다": "Already in that order",
    "이 열로 오름차순 정렬했습니다 (Ctrl+Z 로 되돌리기)": "Sorted ascending by this column (Ctrl+Z to undo)", "이 열로 내림차순 정렬했습니다 (Ctrl+Z 로 되돌리기)": "Sorted descending by this column (Ctrl+Z to undo)",
    "머리 행을 나누려고 표 객체로 바꿨습니다(서식·글은 그대로)": "Converted to a table object to split the header row (formatting and text kept)", "그 사이 표가 바뀌어 그만두었습니다 - 다시 해 주세요": "The table changed in the meantime - please try again",
    "열이 너무 많아집니다(20열까지)": "Too many columns (up to 20)", "행이 너무 많아집니다(60행까지)": "Too many rows (up to 60)",
    "머리 행": "Header row",
    "표 객체 - 줄 = 행, 칸은 \" | \" (셀 서식은 남음)": "Table object - line = row, \" | \" = cell (cell formatting is kept)", 
    "마지막 행·열은 지울 수 없습니다": "The last row or column cannot be deleted", "합친 셀을 가르게 되어 옮기지 않았습니다 - 병합을 풀고 옮기세요": "Not moved - it would split merged cells. Unmerge first.", "병합/풀기 - 왼쪽 위 셀의 글만 남고 덮인 셀은 가려집니다": "Merge/unmerge - only the top-left cell's text stays; covered cells are hidden",
    "셀 서식을 넣기 위해 표 객체로 바꿨습니다(서식·글은 그대로)": "Converted to a table object for cell formatting (formatting and text kept)",
    // ---- 0.22.16 덱 탭
    "새 덱": "New deck", "템플릿(시트 테마)": "Template (sheet theme)", "엔진 기본": "Engine default", "그림·PDF·글·pptx/docx/xlsx": "Images · PDF · text · pptx/docx/xlsx", "새 시트": "New sheet", "＋ 새 시트": "＋ New sheet", "새 시트 만들기": "Create a new sheet", "시트": "Sheet", "페이지": "Page", "＋ 새 페이지": "＋ New page", "글을 쓰는 문서를 AI 와 함께 만듭니다": "Create a text document together with AI", "글을 쓰는 문서 - docx·PDF 로 내보냅니다": "A text document - exports to docx · PDF", "셀을 채우는 표 문서 - AI 에게 범위를 골라 요청하고 xlsx 로 내보냅니다": "A table document of cells - select a range to ask AI, exports to xlsx", "셀을 채우는 표 문서를 AI 와 함께 만듭니다": "Create a table document of cells together with AI", "발표 자료": "Presentation", "표 · 계산": "Tables · calculation", "덱 목록 - 골라서 이동 · 새 덱": "Deck list - pick to switch · new deck", "앞의 덱 탭 보기": "Show earlier deck tabs", "뒤의 덱 탭 보기": "Show later deck tabs", "덱(장) - 누르면 바뀐다 · 끌어서 좌우 이동": "Decks - click to switch · drag to scroll",
    // ---- 0.22.15 - 내용 유지 유형 전환·넘침 경고·섹션 접기·차트 데이터 표·자동 정리
    "▦ 표로 편집": "▦ Edit as table", "표 격자에서 셀을 고쳐 쓴다(행·열 추가, Excel 붙여넣기)": "Edit cells in a grid (add rows/columns, paste from Excel)", "Excel 에서 복사한 탭 구분 줄도 됩니다": "Tab-separated lines copied from Excel also work",
    "차트 데이터 - 표로 편집": "Chart data - edit as table", "셀을 눌러 고치고 Tab 으로 이동 · 빈 값 = 없는 값": "Click a cell to edit, Tab to move · empty = no value", "＋ 행(범주)": "＋ Row (category)", "＋ 열(계열)": "＋ Column (series)", "－ 마지막 행": "－ Last row", "－ 마지막 열": "－ Last column",
    "⚒ 자동 정리": "⚒ Auto tidy", "AI 없이 기계적으로 - 슬라이드 밖 요소를 안으로, 글자가 넘치는 상자를 늘린다(자리가 있을 때)": "Mechanical, no AI - moves off-slide elements inside and grows overflowing text boxes (when there is room)",
    "자동 정리 (검사 결과 - 안으로·상자 늘리기)": "Auto tidy (check results - move inside · grow boxes)", "차트 데이터 표로 편집": "Edit chart data as table", "먼저 검사를 돌리세요": "Run the check first",
    "자동으로 고칠 수 있는 항목이 없습니다 - 겹침·대비는 ✨ 세션에 고치기 요청으로": "Nothing can be fixed automatically - for overlaps and contrast use ✨ Ask the session",
    "펼치기": "Expand", "접기": "Collapse",
    // ---- 0.22.14 편집 편의 - 찾기/바꾸기·서식 복사·다른 덱에서 가져오기·대체 텍스트·유인물·펜·노트 칩
    "이 장 글꼴": "Slide fonts", "덱 글꼴": "Deck fonts", "섹션": "Section", "PPTX 구분(섹션)": "PPTX section", "대체 글": "Alt text", "대체 텍스트(접근성)": "Alt text (accessibility)", "보조 제목": "Secondary title", "보조 형식": "Secondary format", "값축 제목": "Value axis title", "범주 제목": "Category title",
    "찾을 글 (Enter = 다음)": "Find (Enter = next)", "바꿀 글": "Replace with", "노트 포함": "Include notes", "이것만 바꾸기": "Replace this", "모두 바꾸기": "Replace all", "정규식 오류": "Invalid regex",
    "글을 치면 덱 전체(글·글머리·표·차트 라벨·노트)에서 찾습니다 · 퍼지 찾기, Aa/ab/.* 토글": "Type to search the whole deck (text, bullets, table cells, chart labels, notes) · fuzzy, Aa/ab/.* toggles", "없습니다": "No matches",
    "찾기/바꾸기 (덱 전체)": "Find / replace (whole deck)", "다른 덱에서 장 가져오기": "Import slides from another deck", "지금 장 다음에 가져오기": "Insert after current slide", "모두 선택": "Select all", "선택 해제": "Clear selection", "읽는 중…": "Loading…", "가져올 장을 고르세요": "Pick slides to import",
    "서식 복사": "Copy formatting", "서식 적용": "Apply formatting", "서식 복사 - 누른 뒤 적용할 요소를 클릭 (Ctrl+Shift+C 복사 · Ctrl+Shift+V 적용 · 두 번 클릭 = 여러 요소에 계속)": "Copy formatting - then click the element to apply (Ctrl+Shift+C copy · Ctrl+Shift+V apply · double-click = keep applying)",
    "서식 복사 - 적용할 요소를 누르세요 (Esc 취소)": "Formatting copied - click an element to apply (Esc cancels)", "서식 복사 - 요소를 눌러 계속 적용, Esc 로 끝": "Formatting copied - click elements to keep applying, Esc to stop", "기본 서식을 지웠습니다": "Default formatting cleared",
    "대체 텍스트": "Alt text", "그림을 설명하는 한 문장(접근성 · PPTX 대체 텍스트)": "One sentence describing the image (accessibility · PPTX alt text)",
    "유인물 PDF - 쪽당 3장 + 메모 줄": "Handout PDF - 3 per page + note lines", "유인물 PDF - 쪽당 6장": "Handout PDF - 6 per page", "노트 페이지 PDF - 슬라이드 + 발표자 노트": "Notes pages PDF - slide + speaker notes",
    "✨ 이 장 노트 쓰기": "✨ Write notes for this slide", "✨ 빈 노트 모두 쓰기": "✨ Write all empty notes", "세션이 이 슬라이드의 발표자 노트를 씁니다 - 본문은 바꾸지 않음": "The session writes this slide's speaker notes - body unchanged", "세션이 노트가 빈 모든 슬라이드의 노트를 씁니다": "The session writes notes for every slide with empty notes",
    "비즈니스 어투로": "Business tone", "영어로 번역": "Translate to English", "다른 표현 2안": "Two alternative phrasings",
    "펜·레이저 끔": "Pen and laser off", "찾기/바꾸기": "Find / replace", "발표 중": "While presenting",
    // ---- 0.22.13 차트 - 누적 가로·100% 누적·콤보·보조 축·축 제목·숫자 형식
    "세로 100%": "Column 100%", "누적 가로": "Stacked bar", "가로 100%": "Bar 100%", "콤보 막대+선": "Combo bar + line",
    "값 축 제목": "Value axis title", "범주 축 제목": "Category axis title", "숫자 형식": "Number format", "(없음) 예: 억 원": "(none) e.g. $M", "(없음) 예: 분기": "(none) e.g. Quarter",
    "눈금·값 표시의 숫자 형식(Excel 식) - PPTX 는 같은 형식 코드. 100% 누적은 비우면 0%": "Number format for ticks and labels (Excel style) - PPTX uses the same format code. 100% stacked defaults to 0%",
    "선 계열": "Line series", "계열 이름 또는 번호(0부터), 쉼표로 - 비우면 마지막 계열": "Series names or 0-based numbers, comma separated - empty = last series", "선으로 그릴 계열 - 나머지는 막대": "Series drawn as lines - the rest are bars",
    "보조 축": "Secondary axis", "선은 오른쏙 축": "Lines on right axis", "선은 오른쪽 축": "Lines on right axis", "보조 축 제목": "Secondary axis title", "보조 숫자 형식": "Secondary number format", "보조 축 최댓값": "Secondary axis max",
    "색은 `colors` (요소 JSON, 색 토큰 또는 #hex 목록). 빈 값·글자는 없는 값. 데이터는 종류가 바뀌어도 그대로.": "Colors via `colors` (element JSON, tokens or #hex list). Empty cells and text = no value. Data stays when the kind changes.",
    // ---- 0.22.12 표 셀별 채움·테두리·격자
    "셀 채움": "Cell fill", "셀 테두리": "Cell borders", "격자": "Grid", "가로선만": "Rows only", "모든 칸": "All cells",
    "행,열,색; … (* = 줄 전체 · 예: 2,*,s1; 1,3,primary-container)": "row,col,color; … (* = whole line · e.g. 2,*,s1; 1,3,primary-container)",
    "셀 바탕색 - 색은 토큰 이름(#hex 도 됨). 행이나 열에 * 를 쓰면 그 줄 전체. 머리 행도 0행. PPTX 셀 채움과 같다": "Cell background - color token (or #hex). * in row or column = the whole line. Header row is row 0. Same as PPTX cell fill",
    "행,열,변,색,두께; … (변 = T B L R 조합 · 예: 3,*,T,primary,2)": "row,col,sides,color,width; … (sides = any of T B L R · e.g. 3,*,T,primary,2)",
    "셀 테두리 - 변은 T(위) B(아래) L(왼) R(오른) 조합, 색·두께는 선택(기본 rule 색 1px). * = 그 줄 전체. 합계 행 위 굵은 선 = 행,*,T,색,2": "Cell borders - sides are any of T(top) B(bottom) L(left) R(right); color and width optional (default rule color 1px). * = whole line. Thick line above a total row = row,*,T,color,2",
    // ---- 0.22.11 글 표기·도형 테두리 선·액자 색·숨김 슬라이드·구분(섹션)
    "표·차트는 묶을 수 없습니다 - PPTX 묶음에 넣지 못합니다": "Tables and charts cannot be grouped - PPTX groups cannot contain them",
    // ---- 그림 테두리(공용 칸 nexa-shape.js - 슬라이드 그림 속성 · 오른쪽 메뉴 · 색 창. 도형 선 칸과 같이 쓰는 문구 포함)
    "테두리 없음": "No border", "테두리 실선": "Border solid", "테두리 점선": "Border dotted", "테두리 파선": "Border dashed", "테두리 짧은 파선": "Border short dash", "테두리 파선-점선": "Border dash-dot", "테두리 긴 파선": "Border long dash", "테두리 긴 파선-점선": "Border long dash-dot", "테두리 긴 파선-점선-점선": "Border long dash-dot-dot", "테두리 굵기": "Border width", "테두리 투명도(%)": "Border transparency (%)",
    "굵기(pt)": "Width (pt)", "긴 점선": "Dashed (long)", "가늘게": "Thin", "검정": "Black", "회색": "Gray", "지금 색": "Current color", "색…": "Color…", "검정(기본)": "Black (default)",
    "다른 색 고르기(표준 색 · 직접 고르기)": "Pick another color (standard colors · custom)",
    // ---- 그림자 값 칸(공용 칸 nexa-shape.js - 슬라이드 도형 · 글 상자 · 그림 속성)
    "그림자 값": "Shadow values", "흐림": "Blur", "가로": "Horizontal", "투명도(%)": "Transparency (%)", "흐림(px)": "Blur (px)", "가로 거리(px - 오른쪽 +)": "Horizontal offset (px - right +)",
    "세로 거리(px - 아래 +)": "Vertical offset (px - down +)", "그림자 색 고르기": "Pick shadow color", "그림자 투명도(%) - 0 = 불투명": "Shadow transparency (%) - 0 = opaque",
    // ---- 그림 자르기 칸(공용 칸 nexa-shape.js - 페이지 그림 개체 · 시트 그림 · "위" · "아래" · "자르기 없음" 은 위에 있다)
    "효과 세기": "Effect strength", "오른쪽으로 15°": "Rotate right 15°", "왼쪽으로 15°": "Rotate left 15°", "자르기(%)": "Crop (%)","왼": "Left", "오른": "Right", "왼쪽을 자를 비율(%)": "Share of the left side to crop (%)", "위를 자를 비율(%)": "Share of the top to crop (%)",
    "오른쪽을 자를 비율(%)": "Share of the right side to crop (%)", "아래를 자를 비율(%)": "Share of the bottom to crop (%)", "자르기를 모두 없앤다": "Remove all cropping",
    // ---- 그림 대체 텍스트 칸(공용 칸 nexa-shape.js - 페이지 그림 개체 · "대체 텍스트" · "투명도(%)" 는 위에 있다)
    "그림 설명(대체 텍스트)": "Image description (alt text)",
    "테두리 선": "Border line", "테두리 색": "Border color", "테두리 px": "Border px", "수준 기본": "Level default", "액자 두께 - 비우면 수준(약 3·중 6·강 10)": "Frame thickness - empty = level (light 3 · medium 6 · strong 10)",
    "구분(섹션)": "Section", "장 표지 - 제목으로 자동": "Chapter cover - from the title", "PPTX 구분(섹션) 이름 - 이 슬라이드부터 새 구분이 시작된다. 장 표지(chapter) 레이아웃은 비워도 제목으로 자동": "PPTX section name - a new section starts at this slide. Chapter cover layouts use the title when empty",
    "발표·인쇄·PDF 에서 건너뛰고 PPTX 에서는 숨김 슬라이드가 된다": "Skipped in presentation, print and PDF; hidden slide in PPTX", "숨김 슬라이드": "Hidden slide", "숨김": "Hidden", "숨김 슬라이드 - 발표·인쇄에서 건너뜀": "Hidden slide - skipped in presentation and print",
    // ---- 공통 · 메뉴
    "홈": "Home", "새 슬라이드 만들기": "New slides", "폴더·저장소 열기": "Open folder / repo", "튜토리얼": "Tutorial", "데모": "Demo", "템플릿": "Templates",
    "샘플 둘러보기": "Browse samples", "템플릿 검토": "Template review", "슬라이드 유형 검토": "Slide type review", "최근 작업": "Recent work", "최근 작업 찾기": "Find recent work",
    "기준 폴더 설정": "Settings", "계정": "Account", "계정 · 사용자 관리": "Account · Users", "로그아웃": "Log out", "로그인": "Log in", "기본 메뉴": "Main menu",
    "기본 메뉴 열기": "Open main menu", "메뉴 닫기": "Close menu", "nexa-slide 홈": "nexa-slide home", "이름·경로로 찾기": "Search by name or path",
    "찾는 작업이 없습니다": "No matching work", "아직 연 작업이 없습니다": "No recent work yet", "표시 언어": "Display language", "시스템": "System", "시스템 기본": "System default",
    "기본 메뉴 - 홈 · 새로 만들기 · 튜토리얼 · 데모 · 템플릿 · 샘플 · 최근 작업": "Main menu - home · new · tutorial · demo · templates · samples · recent work", "(폴더 없음)": "(folder missing)",
    "닫기": "Close", "취소": "Cancel", "저장": "Save", "삭제": "Delete", "추가": "Add", "열기": "Open", "시작": "Start", "확인": "OK", "복사": "Copy", "복사했습니다": "Copied",
    "바꾸기": "Change", "받기": "Download", "등록": "Register", "찾아보기": "Browse", "기본으로": "Reset to default", "없음": "None", "기본": "Default", "자동": "Auto",
    "오류": "Error", "경고": "Warning", "정상": "OK", "실패": "Failed", "처리 중": "Working", "처리 중...": "Working...", "대기": "Waiting", "완료": "Done", "초안": "Draft",
    "불러오는 중": "Loading", "불러오는 중…": "Loading…", "연결 중…": "Connecting…", "올리는 중…": "Uploading…", "저장 중…": "Saving…", "저장됨": "Saved", "저장 대기": "Pending save",
    "저장 실패": "Save failed", "저장 실패:": "Save failed:", "응답 없음": "No response", "설정을 저장했습니다": "Settings saved", "저장하지 못했습니다": "Could not save",
    "방금": "just now", "오늘": "today", "마지막": "last", "마지막 확인": "last seen", "이름": "Name", "경로": "Path", "종류": "Kind", "값": "Value", "모델": "Model", "에이전트": "Agent", "사용자 관리": "User management",
    // ---- 로그인 · 계정
    "nexa-slide 로그인": "nexa-slide login", "nexa-slide 계정": "nexa-slide account", "최초 관리자 설정": "Initial admin setup", "아이디": "User ID", "비밀번호": "Password",
    "비밀번호 (8자 이상)": "Password (8+ characters)", "비밀번호 다시": "Confirm password", "관리자 만들기": "Create admin", "두 비밀번호가 다릅니다": "Passwords do not match",
    "서버에 연결할 수 없습니다": "Cannot reach the server", "시작 페이지와 작업 공간은 로그인한 사용자만 쓸 수 있습니다.": "Only signed-in users can use the start page and workspaces.",
    "비밀번호를 잊었으면 이 PC 에서": "Forgot your password? On this PC run", "— 원격에서 초기화할 길은 없습니다.": "— there is no remote reset.",
    "비밀번호 변경": "Change password", "현재 비밀번호": "Current password", "새 비밀번호 (8자 이상)": "New password (8+ characters)", "새 비밀번호 다시": "Confirm new password",
    "바꾸면 다른 기기의 로그인은 모두 끊기고 이 기기만 남습니다.": "Changing it signs out every other device; only this one stays signed in.",
    "관리자가 정한 임시 비밀번호로 들어왔습니다 — 지금 새 비밀번호로 바꿔 주세요.": "You signed in with a temporary password set by an admin — please set a new one now.",
    "바꿨습니다": "Changed", "바꾸지 못했습니다": "Could not change", "바꾸지 못했습니다:": "Could not change:", "반영했습니다": "Applied", "관리자": "admin", "나": "me", "임시 비밀번호": "temporary password",
    "역할": "Role", "만든 날": "Created", "관리자 해제": "Remove admin", "관리자로": "Make admin", "비밀번호 초기화": "Reset password", "사용자 추가": "Add user", "일반 사용자로 변경": "change to regular user",
    "관리자로 지정": "make admin", "넣지 못했습니다": "Could not add",
    // ---- 시작 페이지
    "nexa-slide 시작": "nexa-slide start", "무엇을 만들까요?": "What will you make?", "제목": "Title", "시작용 내용": "Starter content", "목적": "Purpose", "대상(청중)": "Audience",
    "작성 방향": "Direction", "참고 자료": "Materials", "저장 위치": "Location", "저장 위치 고르기": "Choose location", "기본 위치": "Default location", "폴더·저장소 지정": "Choose folder / repo",
    "작업 공간 폴더": "Workspace folder", "하위 폴더 (비우면 그 폴더가 저장소 루트)": "Subfolder (empty = that folder is the repo root)", "포트": "Port",
    "Claude 세션에 초안 작성 요청 남기기": "Leave a draft request for the Claude session", "만들고 Studio 열기": "Create and open Studio", "또는 명령으로 만들기": "Or create with a command",
    "① 작업 공간 만들기 + 덱 빌드": "① Create workspace + build deck", "② 서버 시작 →": "② Start server →", "를 브라우저로 엽니다": "then open it in a browser",
    "만들 위치: 폴더를 고르세요": "Location: choose a folder", "저장할 폴더를 고르세요": "Choose a folder to save in", "만들지 못했습니다": "Could not create", "그 작업 공간 열기": "Open that workspace",
    "작업 공간을 만들고 서버를 띄우는 중...": "Creating the workspace and starting its server...", "작업 공간을 여는 중...": "Opening the workspace...", "작업 공간 서버를 띄우는 중...": "Starting the workspace server...",
    "폴더 경로": "Folder path", "폴더 경로를 적거나 고르세요": "Type or choose a folder path", "열 폴더 고르기": "Choose a folder to open", "열지 못했습니다": "Could not open",
    "이미 만든 작업 공간(nexa-slide.json 이 있는 폴더)을 엽니다. 작업 공간이 없는 폴더면 그 자리에 새로 만들 수 있습니다.": "Opens an existing workspace (a folder with nexa-slide.json). If the folder has none, you can create one there.",
    "덱": "decks", "서버 시작": "Start server", "서버 중지": "Stop server", "서버만 띄우기(페이지는 그대로)": "Start only the server (stay on this page)", "이 작업 공간 서버 끄기": "Stop this workspace server",
    "목록에서 빼기(폴더는 그대로)": "Remove from list (folder is kept)", "폴더 없음": "Folder missing", "작업 공간 아님": "Not a workspace", "중계": "relay",
    "세션 없음": "No session", "웹 세션": "Web session", "수동 세션": "Manual session", "터미널이 맡음": "handled by a terminal", "끊기": "Disconnect", "끊지 못했습니다": "Could not disconnect", "끊을 수동 세션이 없습니다": "No manual session to disconnect", "터미널 세션의 감시를 끊었습니다 - 이제 [세션 시작]으로 웹 세션을 띄울 수 있습니다": "Disconnected the terminal session's watcher - you can now start a web session with [Start session]", "터미널 세션으로 맡기기": "Hand off to a terminal session", "ⓘ 설정 안내": "ⓘ Setup guide", "설정 안내 — 저장소를 받은 뒤 할 일": "Setup guide — after cloning a repo", "설치 문서": "Install docs",
    "저장소를 받은 뒤 이 PC 에서 할 일 - 실제 경로가 채워진 명령과 복사": "What to do on this PC after cloning - commands with real paths, copyable", "이 작업 공간을 다른 PC 에서 받았을 때 할 일(명령·복사)": "What to do after cloning this workspace on another PC (commands · copy)",
    "명령은 이 PC 의 실제 경로로 채워져 있습니다. 어느 OS 든 ": "Commands are filled with this PC's real paths. On any OS run them with ", "(없으면 ": "(or ", ")로 실행합니다.": ").", "1. 엔진(제작 도구) 저장소 — ": "1. Engine (tool) repo — ", "처음 받을 때 한 번. 이 시작 페이지(허브)를 내주는 서버가 엔진입니다.": "Once, when first cloned. The server serving this start page (hub) is the engine.",
    "엔진 업데이트(받은 뒤 허브·작업 공간 서버 재시작):": "Update the engine (then restart the hub and workspace servers):", "2. 작업 공간(슬라이드) 저장소 — PC 마다 한 번": "2. Workspace (slides) repo — once per PC",
    "③ 이 작업 공간 서버 띄우기(시작 페이지의 [서버 시작]과 같음) · 상태 · 끄기:": "③ Start this workspace server (same as [Start server] on the start page) · status · stop:", "열려 있는 Claude Code 세션(터미널·VS Code)으로 맡기기": "Hand off to an open Claude Code session (terminal · VS Code)", "지금은": "Currently", "웹 엔진 세션": "web engine session", "터미널의 Claude Code 세션이 큐를 맡게 하는 방법(숨김 메뉴)": "How to let a terminal Claude Code session take the queue (hidden menu)", "명령을 복사했습니다": "Command copied", "명령": "Command", "수동 세션이 끝나면(그 터미널에서 Monitor 종료) 웹 세션을 시작할 수 있다": "Once the manual session ends (stop the Monitor in that terminal) a web session can be started", "세션 시작": "Start session", "세션 중지": "Stop session", "중지 중...": "Stopping...",
    "세션을 중지했습니다": "Session stopped", "중지하지 못했습니다": "Could not stop", "중지하지 못했습니다:": "Could not stop:", "시작 중...": "Starting...", "시작하지 못했습니다": "Could not start",
    "사용자 중지": "stopped by user", "유휴 중지": "stopped (idle)", "서버 종료": "server shutdown",
    "웹 세션 시작 —": "Start web session —", "웹 세션 시작": "Start web session", "웹 세션 진행": "Web session progress",
    "서버가 이 작업 공간에서 AI 를 턴마다 실행해 편집기 요청을 처리합니다. 쓰기 범위는 그 작업 공간 폴더뿐이며": "The server runs the AI one turn at a time in this workspace to handle editor requests. It can only write inside that workspace folder, and only",
    "서버가 이 작업 공간에서 AI 를 턴마다 실행해 편집기 요청을 처리합니다. 쓰기 범위는 이 작업 공간 폴더뿐이며": "The server runs the AI one turn at a time in this workspace to handle editor requests. It can only write inside this workspace folder, and only",
    "서버가 이 작업 공간에서 AI 를 턴마다 실행해 편집기 요청을 처리합니다. 어디까지 열지는 아래 접속 프로필로 고릅니다.": "The server runs the AI one turn at a time in this workspace to handle editor requests. Choose how much it can reach with the access profile below.",
    "서버가 이 작업 공간에서 AI 를 턴마다 실행해 화면에서 보낸 요청을 처리합니다. 어디까지 열지는 아래 접속 프로필로 고릅니다.": "The server runs the AI one turn at a time in this workspace to handle requests sent from the screen. Choose how much it can reach with the access profile below.",
    "웹 세션 접속 프로필 - 고를 수 있는 가장 넓은 것": "Web session access profile - the widest one that can be chosen",
    "작업 공간만 - 작업 공간 폴더 안 · 덱 수정": "Workspace only - inside the workspace folder · edit documents", "프로젝트까지 - 저장소 전체 · 웹 검색 · 커밋·push · 등록 도구": "Up to Project - whole repository · web search · commit & push · registered tools",
    "전체까지 - PC 전체 읽기(쓰기는 저장소 안)": "Up to Everything - read the whole PC (writes stay in the repository)",
    "프로젝트·전체 프로필은 관리자(또는 이 PC 직접 접속)만 세션 시작 창에서 고릅니다. 웹 검색·push 로 작업 내용이 외부에 전달될 수 있고, 커밋·push 는 이 PC 의 git 사용자·자격 증명으로 나갑니다. 강제 push·reset --hard·clean·rebase·config·remote 는 어느 프로필에서도 막혀 있습니다. 읽기 폴더·도구는 작업 공간 카드의 🔑 단추로 등록합니다.": "Only admins (or direct access on this PC) can choose the Project and Everything profiles in the session start dialog. Web search and push can send your work outside, and commits and pushes go out as this PC's git user and credentials. Force push, reset --hard, clean, rebase, config and remote stay blocked in every profile. Register read folders and tools with the 🔑 button on the workspace card.",
    "서버가 엔진 worktree 에서 AI 를 턴마다 실행해 승인된 엔진 요청을 처리합니다. 어디까지 할지는 아래 작업 프로필로 고릅니다.": "The server runs the AI one turn at a time in the engine worktree to handle approved engine requests. Choose how far it can go with the work profile below.",
    "고정폭 글꼴": "Monospace font",
    "글로 붙였습니다": "Pasted as text",
    "서식째 글로 붙였습니다 - 서식 없이 붙이려면 Ctrl+Shift+V": "Pasted as formatted text - Ctrl+Shift+V pastes without formatting",
    "슬라이드에 붙일 수 없는 종류의 개체입니다": "This kind of object cannot be pasted into a slide",
    "슬라이드 아래로 넘쳤습니다": "Overflowed below the slide",
    "다른 화면에서 복사한 개체라 여기에는 붙일 수 없습니다": "This object was copied in another screen and cannot be pasted here",
    "문단이 하나는 있어야 개체를 붙일 수 있습니다": "At least one paragraph is needed to paste an object",
    "골라 붙여넣기": "Paste special",
    "개체로": "As objects",
    "복사한 개체 그대로 - 편집할 수 있습니다": "The copied objects as they are - editable",
    "표로": "As a table",
    "편집할 수 있는 표(시트는 셀)로": "As an editable table (cells in a sheet)",
    "그림으로": "As a picture",
    "보이는 모양 그대로 그림 한 장으로": "As one picture, the way it looks",
    "글로": "As text",
    // 시트 골라 붙여넣기 더한 항목(PG-165 · F21 - sheet.js pasteMore)
    "서식만": "Formats only", "값은 그대로 두고 글자 · 색 · 채움 · 테두리 · 표시 형식 · 병합만": "Keep the values; paste only font, color, fill, borders, number format and merges",
    "수식만": "Formulas only", "서식 없이 수식 · 값만(붙일 자리의 서식은 그대로)": "Formulas and values without formatting (the target keeps its formatting)",
    "행/열 바꿈": "Transpose", "행과 열을 바꿔서 - 수식은 값으로": "Swap rows and columns - formulas become values",
    "빈 칸 건너뛰기": "Skip blanks", "원본의 빈 칸은 붙일 자리의 값을 지우지 않습니다": "Blank cells in the source do not clear the target",
    "잘라낸 것은 골라 붙일 수 없습니다 - 복사(Ctrl+C)한 뒤 고르세요": "Cut cells cannot be pasted this way - copy them (Ctrl+C) first",
    "이 항목으로 붙일 표가 없습니다": "No table to paste with this option",
    "서식 없이 글만": "Text only, no formatting",
    "원본 글꼴 유지": "Keep source fonts",
    "서식 있는 표로 - 글꼴은 복사한 곳의 글꼴 이름 그대로": "As a formatted table - keeping the font names from where it was copied",
    "복사할 때 그림도 같이 올리기 - 다른 프로그램에 그림으로 붙일 수 있습니다(끄면 복사가 가벼워집니다)": "Also put a picture on the clipboard when copying - lets other programs paste it as a picture (turn off for lighter copies)",
    "붙여넣을 것이 없습니다": "Nothing to paste",
    "글 상자 안에는 표를 넣을 수 없습니다 - 본문을 누른 뒤 붙이세요": "A table cannot go inside a text box - click the body text, then paste",
    // 낮춰 붙일 때의 까닭 알림(F10 · F11 - nexa-clip.js NOTE)
    "PowerPoint 고유 형식은 서버 PC 에서 편집할 때만 읽힙니다 - 이 기기에서는 PowerPoint 도형 · 표가 그림(또는 글)으로 붙습니다": "PowerPoint's own format can only be read when editing on the server PC - on this device PowerPoint shapes and tables are pasted as pictures (or text)",
    "PowerPoint 고유 형식은 서버 PC 에서 복사할 때만 실립니다 - 이 기기에서 복사한 것은 PowerPoint 에 그림 · HTML 로 붙습니다": "PowerPoint's own format is only added when copying on the server PC - what you copy on this device pastes into PowerPoint as a picture or HTML",
    "수식은 서버 PC 에서 편집할 때만 따라옵니다 - 이 기기에서는 수식 대신 값으로 붙였습니다": "Formulas only come along when editing on the server PC - on this device the values were pasted instead",
    "수식을 제때 받지 못해 값으로 붙였습니다 - 수식이 필요하면 다시 붙여 넣으세요": "The formulas did not arrive in time, so the values were pasted - paste again if you need the formulas",
    "그림을 만들지 못했습니다": "Could not make the picture",
    "글을 넣을 자리에 커서를 두세요": "Put the cursor where the text should go",
    "클립보드를 읽지 못했습니다 - 브라우저가 권한을 물으면 허용해 주세요(https 또는 localhost 에서만 됩니다)": "Could not read the clipboard - allow it if the browser asks (works only on https or localhost)",
    "접속 프로필": "Access profile", "작업 프로필": "Work profile", "- 이 세션이 어디까지 할 수 있는지": "- how far this session can reach", "프로젝트": "Project", "개발": "Development",
    "이 작업 공간 폴더 안에서만 일합니다": "Works only inside this workspace folder", "저장소 전체를 다루고 기록까지 남깁니다": "Works across the whole repository and records its changes",
    "이 PC 의 다른 폴더 자료까지 읽습니다(쓰기는 저장소 안)": "Also reads material in other folders on this PC (writes stay in the repository)",
    "엔진 worktree 안에서 고치고 커밋까지 합니다": "Edits inside the engine worktree and commits", "터미널에서 연 개발 세션과 같은 수준으로 일합니다": "Works at the same level as a development session opened in a terminal",
    "문서 수정": "Edit documents", "저장소 전체": "Whole repository", "웹 검색": "Web search", "커밋·push": "Commit & push", "등록 도구": "Registered tools", "PC 전체 읽기": "Read whole PC",
    "엔진 코드 수정": "Edit engine code", "검증 실행": "Run checks", "명령 실행": "Run commands", "병합·push": "Merge & push", "서버 재시작": "Restart servers",
    "작업 공간 밖을 엽니다 - 웹 검색·push 로 작업 내용이 외부에 전달될 수 있습니다.": "This opens access beyond the workspace - web search and push can send your work outside.",
    "이 PC 의 어느 폴더든 읽습니다(비밀번호·키가 든 자리는 제외) - 웹 검색·push 로 작업 내용이 외부에 전달될 수 있습니다.": "Reads any folder on this PC (except places that hold passwords and keys) - web search and push can send your work outside.",
    "이 PC 에서 python·node·git·PowerShell 명령을 사람 확인 없이 실행하고 main 에 병합·push 합니다. 강제 push·reset --hard·삭제·배포(engine_deploy)는 막혀 있습니다. 믿을 수 있는 요청만 승인해 두세요.": "Runs python, node, git and PowerShell commands on this PC without human confirmation, and merges and pushes to main. Force push, reset --hard, deletion and deployment (engine_deploy) stay blocked. Approve only requests you trust.",
    "설정에서 막아 둔 프로필입니다": "This profile is blocked in settings", "관리자만 고를 수 있습니다": "Only admins can choose this", "claude 에서만 쓸 수 있습니다": "Available with claude only",
    "명령만 허용됩니다.": "commands are allowed.", "에이전트·로그인 상태를 확인하는 중…": "Checking agents and login…", "에이전트 상태를 읽지 못했습니다": "Could not read agent status",
    "모델 ID 직접 입력": "Type a model ID", "직접 입력": "Custom", "이 작업 공간 기본으로 저장": "Save as this workspace's default", "이 PC 만": "this PC only", "공유(nexa-slide.json)": "shared (nexa-slide.json)",
    "이 PC 만(nexa-slide.local.json)": "this PC only (nexa-slide.local.json)", "공유": "shared", "모델을 고르거나 입력하세요": "Choose or type a model",
    "서버를 확인하고 세션을 시작하는 중...": "Checking the server and starting the session...", "엔진 worktree 를 확인하고 세션을 시작하는 중...": "Checking the engine worktree and starting the session...",
    "허브 서버가 옛 판입니다 - 운영자가": "The hub server is an old build — the operator must run", "- 로그인 안 됨": "- not signed in", "- 미설치": "- not installed", "(미확인)": "(unverified)", "미설치": "not installed", "설치됨": "installed",
    "기본(claude)": "default (claude)", "기본(opus)": "default (opus)", "AI 세션 전역 기본": "AI session global defaults", "claude 모델 목록(쉼표)": "claude model list (comma-separated)", "codex 모델 목록(쉼표)": "codex model list (comma-separated)",
    "유휴 (분)": "Idle (min)", "턴 (분)": "Turn (min)", "동시 세션 (개)": "Concurrent sessions", "턴당 도구 반복": "Tool calls per turn", "예산 ($)": "Budget ($)", "웹 검색 허용(WebSearch·WebFetch) - 세션 시작 창에서 세션마다 켠다": "Allow web search (WebSearch · WebFetch) - enabled per session in the start dialog",
    "켜면 그 세션이 외부 웹을 검색·열람합니다. 슬라이드·요청 내용이 검색어·요청 URL 로 외부에 전달될 수 있습니다. 턴 로그에 요청한 URL 이 남습니다.": "When on, that session searches and reads the external web. Slide and request content may be sent outside as search terms or request URLs. Requested URLs are kept in the turn log.",
    "이 세션에 웹 검색 허용(WebSearch·WebFetch)": "Allow web search in this session (WebSearch · WebFetch)", "- 관리자만": "- admin only", "웹 허용": "web allowed", "서버 작업 보기": "Open server work", "데스크톱 알림 켜기": "Enable desktop notifications", "확인 명령": "Command to check", "이 세션은 아직 첫 턴 전이라 claude --resume 로 열리지 않습니다 - 요청을 하나 처리한 뒤에 다시 시도": "This session has not run its first turn yet, so claude --resume cannot open it - try again after it handles a request", "아직 첫 턴 전 - 대화 파일이 없어 claude --resume 로는 안 열린다(요청을 처리한 뒤부터)": "Before the first turn - no conversation file yet, so claude --resume cannot open it (after it handles a request)", "확인 명령(claude --resume) 복사": "Copy command (claude --resume)", "세션 ID 를": "Session ID", "확인 명령을": "Command", "git 기록 허용(add·commit·branch·switch·merge·stash·tag)": "Allow git commits (add · commit · branch · switch · merge · stash · tag)", "push 허용(git push·pull·fetch - git 기록을 함께 켬)": "Allow push (git push · pull · fetch - also enables git commits)",
    "저장소 루트 접근(작업 공간을 품은 저장소의 문서 읽기·쓰기)": "Repository root access (read/write docs in the repo containing the workspace)", "이 세션에 열린 권한": "Permissions granted to this session", "이 세션은 웹 검색(WebSearch·WebFetch)을 쓸 수 있다": "This session can use web search (WebSearch · WebFetch)",
    "이 세션이 외부 웹을 검색·열람합니다 - 슬라이드·요청 내용이 검색어·URL 로 외부에 전달될 수 있습니다(claude 만, 실행 중 세션은 다시 시작해야 바뀜).": "This session searches and reads the external web - slide and request content may be sent outside as search terms or URLs (claude only; a running session must be restarted to change this).",
    "이 세션이 외부 웹을 검색·열람합니다 - 슬라이드·요청 내용이 검색어·URL 로 외부에 전달될 수 있습니다(claude 만).": "This session searches and reads the external web - slide and request content may be sent outside as search terms or URLs (claude only).", "에이전트 상태 확인 중…": "Checking agents…",
    "제작 기준 폴더": "Projects root folder", "새로 만들 때 기본 위치입니다. 비우면 운영체제의 문서 폴더 아래": "Default location for new workspaces. Leave empty to use the OS Documents folder's",
    "를 씁니다.": "subfolder.", "기준 폴더 고르기": "Choose root folder", "작업 공간을 이 주소로 열기 -": "Open workspaces through this address -",
    "서버 작업": "Server work", "서버 요청": "Server requests", "서버 작업 목록": "Server work list", "← 시작 페이지": "← Start page", "다시 읽기": "Reload", "제목·내용·답·요청자·커밋으로 찾기 (예: 글머리, kiros33) - 기본 퍼지 · #9 = 요청 9, #1,5,8-9 = 여러 건": "Search title, body, reply, requester, commit (e.g. bullet, kiros33) - fuzzy by default · #9 = request 9, #1,5,8-9 = several", "최근 것이 위. 제목을 누르면 내용·답·첨부를 펼칩니다. 관리자는 승인·거절·적용됨·삭제를 여기서도 할 수 있습니다.": "Newest first. Click a title to expand body · reply · attachments. Admins can approve · reject · mark applied · delete here too.", "찾는 요청이 없습니다": "No matching requests", "nexa-slide 엔진 개발": "nexa-slide engine development", "요청 추가": "Add request", "처리할 요청 없음": "No pending requests", "관리자에게 시작 요청": "Ask an admin to start", "관리자에게 시작 요청됨": "Admin asked to start", "관리자에게 세션 시작을 요청했습니다": "Asked an admin to start the session",
    "- 그림은 Ctrl+V 로 붙여 넣기, 파일은 끌어다 놓기": "- paste images with Ctrl+V, drop files", "- Enter = 큐에 넣기, Shift+Enter = 줄바꿈 · 그림은 Ctrl+V 로 붙여 넣기, 파일은 끌어다 놓기": "- Enter = add to queue, Shift+Enter = newline · paste images with Ctrl+V, drop files", "첨부를 올리는 중입니다": "Attachments are still uploading", "운영 트리(main)": "production tree (main)", "요청 제목": "Request title", "내용(무엇이 왜 필요한지 · 재현 방법)": "Details (what, why, how to reproduce)",
    "큐에 넣기": "Add to queue", "승인 대기": "Awaiting approval", "완료(적용 대기)": "Done (awaiting apply)", "거절": "Rejected", "적용됨": "Applied", "승인": "Approve", "목록에서 지우기": "Remove from list",
    "엔진 변경 요청이 없습니다. 작업 공간 세션이 엔진 한계를 만나면 여기로 넘기고, 직접 적을 수도 있습니다.": "No engine change requests. Workspace sessions hand off engine limits here, and you can add your own.",
    "엔진 상태를 읽지 못했습니다": "Could not read engine status", "엔진 세션": "Engine session", "엔진 개발 세션 진행": "Engine session progress", "진행": "Progress", "진행 보기": "Show progress",
    "엔진 요청 큐를 처리하는 개발 세션을 띄웁니다(엔진 worktree, 관리자)": "Start the development session that works the engine request queue (engine worktree, admin only)",
    "엔진 세션을 중지했습니다": "Engine session stopped", "main 에 병합·재시작한 뒤": "after merging into main and restarting", "세션": "session",
    "데모 열기": "Open demo", "▶ 데모 열기": "▶ Open demo", "데모를 준비하는 중... (처음 한 번 복사)": "Preparing the demo... (copied once)", "데모를 열지 못했습니다": "Could not open the demo",
    "데모 - 기능 훑어보기": "Demo - a quick tour", "데모는 내 작업과 섞이지 않습니다": "The demo stays separate from your work", "데모에서 해 볼 것": "Things to try in the demo",
    "미리 보기": "Preview", "이 템플릿으로 만들기": "Create with this template", "이 내용으로 시작": "Start with this content", "이 조합으로 만들기": "Create with this combination",
    "미리 보기를 만드는 중... (조합마다 처음 한 번은 빌드합니다)": "Building the preview... (built once per combination)", "미리 보기를 만들지 못했습니다": "Could not build the preview",
    "레이아웃 견본": "Layout samples", "레이아웃 견본(레이아웃마다 한 장)": "Layout samples (one slide per layout)", "빈 시작(표지 · 글머리 · 표 · 정리 · 끝 5장)": "Blank start (cover · bullets · table · summary · end — 5 slides)",
    "샘플 등록": "Register sample", "등록했습니다": "Registered", "등록한 샘플이 없습니다. 아래에서 참고할 사이트를 등록하세요.": "No samples yet. Register sites to reference below.",
    "튜토리얼 - 처음 만드는 슬라이드": "Tutorial - your first slides", "폴더 고르기": "Choose folder", "이 폴더": "This folder", "이 폴더 선택": "Select this folder", "위 폴더": "Parent folder",
    "하위 폴더가 없습니다": "No subfolders", "열 수 없는 폴더입니다": "Cannot open this folder", "저장소": "repo", "작업 공간": "workspace", "문서": "Documents", "제작 기준": "Projects root",
    "시작 정보를 읽지 못했습니다:": "Could not load start page info:", "명령을 만들지 못했습니다": "Could not build the command", "제목을 적으면 명령의 제목·폴더 이름이 채워집니다": "Enter a title to fill in the command's title and folder name",
    "저장할 폴더를 고르면 명령의 <폴더> 가 채워집니다": "Choose a folder to fill in <folder> in the command", "선택했습니다 - Ctrl+C 로 복사하세요": "Selected - press Ctrl+C to copy",
    "시작 페이지": "Start page", "작업 공간 서버": "Workspace server", "한 주소로 중계": "single-address relay",
    // ---- 편집기 머리줄 · 모드 · 칩
    "편집": "Edit", "선택": "Select", "그리기": "Draw", "✎ 편집": "✎ Edit", "◎ 선택": "◎ Select", "✐ 그리기": "✐ Draw", "⚠ 검사": "⚠ Check", "✨ 레이아웃 고치기": "✨ Fix layout", "✨ 다듬기": "✨ Polish",
    "✨ 세션에 고치기 요청": "✨ Ask session to fix", "＋ 추가 ▾": "＋ Add ▾", "＋ 새 슬라이드": "＋ New slide", "+ 새 슬라이드": "+ New slide", "▶ 발표": "▶ Present", "발표": "Present", "기록": "History", "변경": "Changes",
    "내보내기 ▾": "Export ▾", "내보내기": "Export", "더 보기": "More", "더보기 - 글꼴 세트·템플릿·단축키": "More - font set · template · shortcuts", "속성": "Properties", "요청": "Requests", "노트": "Notes", "개요": "Outline", "검사": "Check",
    "세션 확인 중": "Checking session", "세션 연결됨": "Session connected", "세션 연결 없음": "No session", "세션 처리 중": "Session working", "작업 중": "Busy", "대기 - 요청 바로 처리": "Idle - requests handled right away",
    "세션 연결됨 - 보낸 요청은 바로 전달된다": "Session connected - sent requests are delivered immediately", "세션 연결 없음 - 보낸 요청은 저장되고, 세션이 감시를 시작하면 전달된다": "No session - sent requests are stored and delivered once a session starts watching",
    "웹 세션 대기 중 - 보낸 요청은 바로 처리된다": "Web session idle - sent requests are handled right away", "Claude Code 세션의 요청 감시 연결 상태": "Connection state of the Claude Code session watching requests",
    "터미널의 Claude Code 세션이 요청 감시(watch_requests)로 맡고 있습니다. 웹 세션으로 바꾸려면 그 감시를 끝내세요.": "A terminal Claude Code session is watching requests (watch_requests). Stop that watcher to switch to a web session.",
    "서버가 Claude 를 띄워 편집기 요청을 처리합니다. 터미널 세션(Monitor)과 함께 쓸 수 없습니다.": "The server runs Claude to handle editor requests. It cannot be used alongside a terminal (Monitor) session.",
    "모델 바꾸기": "Change model", "턴 로그": "Turn log", "로그 없음": "No log", "웹 세션을 중지할까요? 실행 중인 턴이 있으면 바로 종료됩니다.": "Stop the web session? A running turn will be terminated.",
    "이 작업 공간의 웹 세션을 중지할까요? 실행 중인 턴이 있으면 바로 종료됩니다.": "Stop this workspace's web session? A running turn will be terminated.", "엔진 개발 세션을 중지할까요? 실행 중인 턴이 있으면 바로 종료됩니다.": "Stop the engine session? A running turn will be terminated.",
    "웹 세션을 중지했습니다": "Web session stopped", "시작 실패:": "Start failed:", "이 브라우저는 SSE 를 지원하지 않습니다": "This browser does not support SSE", "연결이 끊겨 다시 붙는 중…": "Connection lost - reconnecting…",
    "한도: 유휴": "Limits: idle", "(턴 끝난 뒤)": "(after this turn)",
    // ---- 편집기 본문
    "슬라이드": "Slide", "슬라이드 추가": "Add slide", "슬라이드 복제": "Duplicate slide", "슬라이드 이동": "Move slide", "아래에 새 슬라이드": "New slide below", "유형 바꾸기": "Change type", "빈 슬라이드": "Blank slide",
    "마지막 슬라이드는 지울 수 없습니다": "The last slide cannot be deleted", "슬라이드를 추가했습니다 - 예시 내용을 고쳐 쓰세요 (Ctrl+Z 로 되돌리기)": "Slide added - replace the sample content (Ctrl+Z to undo)",
    "유형을 바꿨습니다 - 제목·노트는 옮겼고 본문은 예시 내용입니다 (Ctrl+Z 로 되돌리기)": "Type changed - title and notes kept, body is sample content (Ctrl+Z to undo)", "유형을 불러오는 중…": "Loading types…", "찾는 유형이 없습니다.": "No matching type.",
    "찾기 - 결정, 추이, 사례…": "Search - decision, trend, case…", "유형으로": "By type", "레이아웃으로": "By layout", "새 슬라이드 실패": "New slide failed",
    "실행 취소 (Ctrl+Z)": "Undo (Ctrl+Z)", "다시 실행 (Ctrl+Y)": "Redo (Ctrl+Y)", "되돌리기": "Revert", "되돌렸습니다 (Ctrl+Z 로 취소 가능)": "Reverted (Ctrl+Z to undo)", "직전으로": "Revert to before",
    // ---- 슬라이드 문단 서식 · 배경(feat/slide-para) - 양쪽 맞춤 · 문단 앞/뒤 간격 · 들여쓰기 · 글머리 5단계 · 번호 시작 값 · 배경 그라데이션/그림
    "단색": "Solid", "시작 색": "Start color", "끝 색": "End color", "각도": "Angle", "그림 고르기…": "Choose picture…", "새 그림 파일을 올려 배경으로": "Upload a new picture file as the background",
    "0 = 왼쪽 → 오른쪽 · 90 = 위 → 아래(시계 방향 - PowerPoint 와 같다)": "0 = left → right · 90 = top → bottom (clockwise - same as PowerPoint)",
    "작업 공간(assetRoot) 기준 경로 - 슬라이드를 채우게 잘라 맞춘다(cover)": "Path relative to the workspace (assetRoot) - cropped to fill the slide (cover)",
    "SVG 그림은 PPTX 배경으로 넣지 못합니다(PPTX 는 밑색만) - PNG · JPG 를 쓰세요": "SVG pictures cannot be a PPTX background (PPTX gets the base color only) - use PNG or JPG",
    "고른 글자 크기(pt) - 비우면 상자 크기": "Size of the selected text (pt) - empty = box size", "☰ 양쪽": "☰ Justify", "문단 앞 간격": "Space before", "문단 뒤 간격": "Space after", "왼쪽 들여쓰기": "Left indent", "첫 줄 (음수 = 내어쓰기)": "First line (negative = hanging)",
    "줄 간격 · 문단 간격 · 세로 정렬": "Line spacing · paragraph spacing · vertical align", "줄 높이 · 항목 간격 · 문단 앞 간격 · 하위 크기": "Line height · item gap · space before · sub size",
    "굵게": "Bold", "굵게 (Ctrl+B)": "Bold (Ctrl+B)", "글자색": "Text color", "채우기": "Fill", "테두리": "Border", "선": "Line", "면": "Face", "글꼴": "Font", "적용 글꼴": "Applied font", "본문": "Body", "고정폭": "Monospace", "고정폭(코드)": "Monospace (code)",
    "크기(px)": "Size (px)", "크기 프리셋": "Size presets", "줄 높이": "Line height", "줄 간격·세로 정렬": "Line spacing · vertical align", "세로 정렬": "Vertical align", "정렬": "Align", "왼쪽": "Left", "가운데": "Center", "오른쪽": "Right", "양쪽": "Justify", "위": "Top", "아래": "Bottom", "세로": "Vertical",
    "복제": "Duplicate", "복제 (Ctrl+D)": "Duplicate (Ctrl+D)", "삭제 (Del)": "Delete (Del)", "삭제 (Delete)": "Delete (Delete)", "잠금": "Lock", "잠금 - 끌기·삭제 막기": "Lock - prevent drag and delete",
    "위치 조정 - 정렬·순서·크기·좌표": "Arrange - align · order · size · position", "슬라이드 기준 정렬": "Align to slide", "가로 가운데": "Center horizontally", "세로 가운데": "Center vertically", "가로 중앙": "Horizontal center", "세로 중앙": "Vertical center",
    "가운데 맞춤": "Align center", "양쪽 맞춤": "Justify", "줄 간격": "Line spacing", "끌어서 끝점 옮기기(Shift = 15° 단위)": "Drag to move the end point (Shift = 15° steps)",
    "왼쪽 맞춤": "Align left", "오른쪽 맞춤": "Align right", "위쪽 맞춤": "Align top", "아래쪽 맞춤": "Align bottom", "왼쪽 정렬": "Align left", "오른쪽 정렬": "Align right", "위쪽 정렬": "Align top", "아래쪽 정렬": "Align bottom",
    "같은 너비": "Same width", "같은 높이": "Same height", "같은 크기": "Same size", "가로 같은 간격": "Distribute horizontally", "세로 같은 간격": "Distribute vertically", "분배 (3개 이상)": "Distribute (3+)", "크기 맞추기 (주 선택 기준)": "Match size (to primary selection)",
    "맨 앞으로": "Bring to front", "맨 뒤로": "Send to back", "앞으로 가져오기": "Bring forward", "뒤로 보내기": "Send backward", "맨 앞으로 가져오기": "Bring to front", "맨 뒤로 보내기": "Send to back", "맨 앞": "Front", "맨 뒤": "Back", "⇊ 맨 뒤": "⇊ Back", "↓ 뒤로": "↓ Backward", "↑ 앞으로": "↑ Forward", "⇈ 맨 앞": "⇈ Front", "⧉ 복제": "⧉ Duplicate", "💬 요청": "💬 Request", "🗑 삭제": "🗑 Delete", "동작": "Actions", "면·테두리": "Fill · border", "⇤ 왼쪽": "⇤ Left", "↔ 가운데": "↔ Center", "⇥ 오른쪽": "⇥ Right", "⤒ 위": "⤒ Top", "↕ 가운데": "↕ Middle", "⤓ 아래": "⤓ Bottom", "크기": "Size", "**굵게** · ==강조== · [[토큰|색]] … ⓘ": "**bold** · ==emphasis== · [[token|color]] … ⓘ", "인라인 표기(겹쳐 쓸 수 있다): **굵게** · ==강조== · [[토큰|색]] · __밑줄__ · *기울임* · ~~취소~~ · ^{위}_{아래} · [[bg:토큰|형광]] · [[link:url|글]]·[[link:#3|글]] · {page}": "Inline syntax (can be nested): **bold** · ==emphasis== · [[token|color]] · __underline__ · *italic* · ~~strike~~ · ^{sup}_{sub} · [[bg:token|highlight]] · [[link:url|text]]·[[link:#3|text]] · {page}", "인라인 강조 표기": "Inline emphasis syntax", "px (PPT = px × 0.75 pt)": "px (PPT = px × 0.75 pt)", "이 요소에 실제로 적용되는 글꼴 - 역할·세트·크기": "The font actually applied to this element - role, set, size", "순서": "Order",
    "잠기지 않은 상자 요소를 2개 이상 고르세요": "Select two or more unlocked box elements", "Shift/Ctrl+클릭 = 여러 개 고르기": "Shift/Ctrl+click = multi-select", "클릭 = 선택 · Ctrl+클릭 = 더하거나 빼기 · Shift+클릭 = 범위 선택": "Click = select · Ctrl+click = add/remove · Shift+click = select range", "여러 요소": "Multiple elements",
    "글자 편집": "Edit text", "이 요소에 요청 메모": "Request memo on this element", "이 요소에 요청": "Request on this element", "이 요소에 요청 메모(세션에 보냄)": "Request memo on this element (sent to the session)", "이 슬라이드에 요청 메모": "Request memo on this slide",
    "잘라내기": "Cut", "붙여넣기": "Paste", "요소 추가": "Add element", "글자": "Text", "상자": "Box", "원": "Ellipse", "화살표": "Arrow", "그림": "Image", "표": "Table", "코드": "Code", "글머리": "Bullets", "글머리 목록": "Bullet list", "도형…": "Shapes…", "모양": "Shape type", "사각형": "Rectangle", "둥근 사각형": "Rounded rectangle", "타원": "Oval", "대괄호 [": "Bracket [", "대괄호 ]": "Bracket ]", "중괄호 {": "Brace {", "중괄호 }": "Brace }", "그림 파일": "Image file", "다이어그램 코드(mermaid)…": "Diagram code (mermaid)…", "다이어그램 코드 수정": "Edit diagram code", "다이어그램 코드 (mermaid)": "Diagram code (mermaid)", "다이어그램 코드 수정 (mermaid)": "Edit diagram code (mermaid)", "그리는 중…": "Rendering…", "셀 병합": "Merge cells", "· 비어 있음": "· empty", "nexa-slide 예제": "nexa-slide example", "지금": "Now", "다음": "Next", "(노트 없음)": "(no notes)", "◀ 이전": "◀ Prev", "시간 다시": "Reset timer", "발표자 보기": "Presenter view", "명령 팔레트 ": "Command palette ", " 에서도 넣을 수 있습니다": " can insert too", "정사각형으로 그려진다(짧은 변 기준). PPTX 는 자유형 도형이라 PowerPoint 에서 색·크기를 고칠 수 있다.": "Drawn square (shorter side). PPTX gets a freeform shape editable in PowerPoint.", "자식은 묶음 상자 기준 좌표. 크기를 바꾸면 자식 위치·크기가 비율로 따라간다. 두 번 클릭 편집은 풀어서.": "Children use group-relative coordinates. Resizing scales them. Ungroup to edit text.", "글은 도형의 글 영역에 가운데.": "Text centered in the shape's text area.", "데이터 - 첫 줄 = 범주 | 계열 이름…, 다음 줄 = 범주 | 값…": "Data - first line = category | series names…, next lines = category | values…", "색은 `colors` (요소 JSON, 색 토큰 또는 #hex 목록). 빈 값·글자는 없는 값.": "Colors via `colors` (element JSON, tokens or #hex). Blank or non-numeric = missing.", "flowchart · sequenceDiagram · classDiagram · stateDiagram · erDiagram · gantt · pie 등 mermaid 문법. 그리면 작업 공간 assets/images/ 에 PNG(+.mmd)로 저장되고 그림 요소가 된다. Ctrl+Enter = 그리기": "mermaid syntax (flowchart · sequenceDiagram · classDiagram · stateDiagram · erDiagram · gantt · pie…). Rendering saves a PNG (+.mmd) under assets/images/ and inserts an image. Ctrl+Enter = render", "넣기 · 기본": "Insert · Basic", "넣기 · 데이터": "Insert · Data", "넣기 · 미디어": "Insert · Media", "넣기 · 도형": "Insert · Shapes", "넣기 · 아이콘": "Insert · Icons", "넣기 · 다이어그램": "Insert · Diagrams", "차트…": "Chart…", "아이콘": "Icon", "아이콘 색": "Icon color", "대비 색": "Contrast color", "데이터": "Data", "미디어": "Media", "다이어그램 코드": "Diagram code", "무엇을 넣을까요? 예: 차트, 별, 화살표  (Enter = 첫 항목)": "What to insert? e.g. chart, star, arrow (Enter = first)", "무엇을 할까요? 넣기·발표·내보내기·검사… (↑↓ 고르고 Enter)": "What to do? insert · present · export · check… (↑↓ then Enter)", "찾는 것이 없습니다": "Nothing matches", "발표 (처음부터)": "Present (from start)", "발표 (지금 슬라이드부터)": "Present (from current)", "레이아웃 검사": "Layout check", "레이아웃 고치기 (세션에 요청)": "Fix layout (ask session)", "다듬기 (세션에 요청)": "Polish (ask session)", "슬라이드 삭제": "Delete slide", "요소 복제": "Duplicate element", "요소 삭제": "Delete element", "최대화 배치 켜기/끄기": "Toggle maximized layout", "오른쪽 패널 보이기/숨기기": "Toggle right panel", "화면 맞춤": "Fit to screen", "단축키 도움말": "Keyboard shortcuts",  "차트": "Chart", "세로 막대": "Column", "누적 세로 막대": "Stacked column", "가로 막대": "Bar", "꺾은선": "Line", "영역": "Area", "원형": "Pie", "도넛": "Doughnut", "범례": "Legend", "값 표시": "Data labels", "눈금선": "Gridlines", "축 최댓값": "Axis max", "글자 크기": "Font size", "PPTX 는 PowerPoint 차트(편집 가능)": "PPTX gets a native PowerPoint chart", "링크": "Link", "그림자": "Shadow", "있음": "On", "자르기 %": "Crop %", "투명도 %": "Transparency %", "PDF 내보내기 (PowerPoint 또는 Chrome)": "Export PDF (PowerPoint or Chrome)", "묶기": "Group", "묶음 풀기": "Ungroup", "묶음": "Group", "글 앞 번호·기호 감지": "Detect leading number/symbol", "켬": "On", "끔": "Off", "행·열": "Rows·cols", "회전(°)": "Rotation (°)", "⇋ 좌우": "⇋ Flip H", "⇅ 상하": "⇅ Flip V", "좌우 뒤집기": "Flip horizontal", "상하 뒤집기": "Flip vertical", "＋행": "+row", "－행": "−row", "＋열": "+col", "－열": "−col", "그림 바꾸기": "Replace image", "다이어그램…": "Diagrams…", "도형": "Shape", "다이어그램": "Diagram", "삼각형": "Triangle", "직각 삼각형": "Right triangle", "마름모": "Diamond", "평행사변형": "Parallelogram", "사다리꼴": "Trapezoid", "오각형": "Pentagon", "육각형": "Hexagon", "팔각형": "Octagon", "오른쪽 화살표": "Right arrow", "왼쪽 화살표": "Left arrow", "위쪽 화살표": "Up arrow", "아래쪽 화살표": "Down arrow", "좌우 화살표": "Left-right arrow", "갈매기형 수장": "Chevron", "오각 화살표": "Pentagon arrow", "별": "Star", "십자형": "Cross", "사각형 설명선": "Rectangular callout", "모서리가 둥근 설명선": "Rounded callout", "원기둥": "Can", "정육면체": "Cube", "순서도: 프로세스": "Flowchart: Process", "순서도: 판단": "Flowchart: Decision", "순서도: 문서": "Flowchart: Document", "순서도: 데이터": "Flowchart: Data", "짧은 파선": "Short dash", "파선-점선": "Dash-dot", "긴 파선": "Long dash", "긴 파선-점선": "Long dash-dot", "긴 파선-점선-점선": "Long dash-dot-dot", "직선": "Straight", "꺾인 연결선": "Elbow connector", "꺾인 연결선(세로 먼저)": "Elbow connector (vertical first)", "굽은 연결선": "Curved connector", "굽은 연결선(세로 먼저)": "Curved connector (vertical first)", "열린 화살표": "Open arrow", "스텔스": "Stealth", "선 경로": "Line route", "시작 화살촉": "Begin arrowhead", "끝 화살촉": "End arrowhead", "기타": "Other", "상하 화살표": "Up-down arrow", "굽은 화살표": "Bent arrow", "U자형 화살표": "U-turn arrow", "줄무늬 오른쪽 화살표": "Striped right arrow", "톱니 오른쪽 화살표": "Notched right arrow", "오른쪽 화살표 설명선": "Right arrow callout", "순서도: 종료": "Flowchart: Terminator", "순서도: 다중 문서": "Flowchart: Multidocument", "순서도: 미리 정의된 처리": "Flowchart: Predefined process", "순서도: 수동 입력": "Flowchart: Manual input", "순서도: 준비": "Flowchart: Preparation", "순서도: 연결자": "Flowchart: Connector", "순서도: 페이지 연결자": "Flowchart: Off-page connector", "순서도: 저장 데이터": "Flowchart: Stored data", "순서도: 자기 디스크": "Flowchart: Magnetic disk", "순서도: 지연": "Flowchart: Delay", "순서도: 병합": "Flowchart: Merge", "순서도: 대조": "Flowchart: Collate", "타원형 설명선": "Oval callout", "구름 모양 설명선": "Cloud callout", "선 설명선 1": "Line callout 1", "별: 꼭짓점 4개": "Star: 4 points", "별: 꼭짓점 6개": "Star: 6 points", "별: 꼭짓점 8개": "Star: 8 points", "별: 꼭짓점 16개": "Star: 16 points", "폭발 1": "Explosion 1", "리본": "Ribbon", "물결": "Wave", "액자": "Frame", "금지": "No symbol", "달": "Moon", "구름": "Cloud", "원호": "Arc", "부분 원": "Partial circle", "현": "Chord", "더하기 기호": "Plus sign", "빼기 기호": "Minus sign", "곱하기 기호": "Multiply sign", "나누기 기호": "Division sign", "등호": "Equal sign", "기본 도형": "Basic shapes", "블록 화살표": "Block arrows", "순서도": "Flowchart", "설명선": "Callouts", "별 및 현수막": "Stars and banners", "수식 도형": "Equation shapes", "프로세스 (갈매기)": "Process (chevrons)", "흐름 (상자·화살표)": "Flow (boxes · arrows)", "순환": "Cycle", "계층 (조직도)": "Hierarchy (org chart)", "열 목록": "Column list", "벤 다이어그램": "Venn diagram", "타임라인": "Timeline", "매트릭스 2×2": "Matrix 2×2", "피라미드": "Pyramid", "PowerPoint 기본 도형(기본 조정값). 글은 도형의 글 영역에 가운데.": "PowerPoint preset shape (default adjustments). Text is centered in the shape's text area.", "글머리 종류": "Bullet style", "글 앞의 번호·기호가 우선": "typed number/symbol wins", "항목": "Items", "하위 항목": "Sub-items", "글자 상자로 바꾸기": "Convert to text box", "≡ 글머리 목록으로 바꾸기": "≡ Convert to bullet list", "실행계획": "Plan", "칩": "Pill", "표 (2×2)": "Table (2×2)", "새 글자": "New text",
    "요소": "Element", "요소 JSON (고급)": "Element JSON (advanced)", "JSON 적용": "Apply JSON", "JSON 형식 오류:": "JSON error:", "JSON 오류:": "JSON error:", "type 필요": "type required",
    "요소를 눌러 요청 메모를 단다 → 아래 바에서 한꺼번에 보내기": "Click an element to leave a request memo → send them together from the bar below", "영역을 그려 요청 메모를 단다 → 아래 바에서 한꺼번에 보내기": "Draw a region to leave a request memo → send them together from the bar below",
    "요소를 끌어 옮기고, 두 번 눌러 글자를 고친다": "Drag elements to move them; double-click to edit text", "편집 - 끌기·크기·글자 직접 수정 (E)": "Edit - drag, resize, edit text (E)", "선택 - 요소를 눌러 요청 메모를 단다 (M)": "Select - click an element to leave a request memo (M)",
    "그리기 - 영역을 표시해 요청 메모를 단다 (D)": "Draw - mark a region to leave a request memo (D)", "박스": "Box", "펜": "Pen", "핀": "Pin", "▭ 박스": "▭ Box", "〰 펜": "〰 Pen", "📍 핀": "📍 Pin", "박스 - 끌어서 영역": "Box - drag a region", "펜 - 자유 곡선": "Pen - freehand", "핀 - 한 지점": "Pin - a point",
    "영역 요청": "Region request", "이 영역에서 무엇을 바꿀까요?": "What should change in this region?", "이 지점에서 무엇을 바꿀까요?": "What should change at this point?",
    "무엇을 바꿀까요? (Enter = 추가, Shift+Enter = 줄바꿈 · 그림은 Ctrl+V 로 붙여 넣기)": "What should change? (Enter = add, Shift+Enter = newline · paste images with Ctrl+V)",
    "그림·파일 붙이기(클립보드 그림은 Ctrl+V, 끌어다 놓기도 됨)": "Attach image/file (Ctrl+V for clipboard images, or drag and drop)", "빼기": "Remove", "첨부하지 못했습니다:": "Could not attach:", "첨부 미리보기": "Attachment preview", "원본 열기": "Open original", "내려받기": "Download", "이전": "Previous", "이 슬라이드의 모든 요청 첨부": "All attachments on this slide", "열기 ↗": "Open ↗", "파일을 읽지 못했습니다": "Could not read the file", "(첨부 참고)": "(see attachment)",
    "메모 남기기": "Leave memo", "메모를 남겼습니다 - 아래 바에서 보내기": "Memo saved - send it from the bar below", "메모를 남겼습니다 - 아래 바에서 한꺼번에 보내기": "Memo saved - send them together from the bar below", "메모를 저장하지 못했습니다": "Could not save the memo",
    "보낼 요청": "Requests to send", "보내기": "Send", "보내지 못했습니다": "Could not send", "보내기 신호를 쓰지 못했습니다": "Could not write the send signal", "모두 취소": "Discard all", "이 슬라이드 취소": "Discard this slide's",
    "이 슬라이드의 메모를 지웠습니다": "This slide's memos were discarded", "모든 메모를 지웠습니다": "All memos were discarded", "이 슬라이드에 메모가 있으면 그 슬라이드만, 없으면 전체를 지운다": "Discards this slide's memos if any, otherwise all of them",
    "세션에 바로 요청했습니다": "Requested from the session right away", "요청을 남겼습니다 - 세션이 연결되면 전달됩니다": "Request saved - delivered once a session connects", "요청하지 못했습니다": "Could not send the request",
    "이 슬라이드는 검사 결과가 없습니다": "This slide has no check results", "Claude 에게 요청": "Ask Claude", "후속 요청": "Follow up", "후속": "follow-up", "앞선 답 보기": "Show previous answer", "이어서 묻거나 답하기 (Enter = 보내기, Shift+Enter = 줄바꿈 · 그림은 Ctrl+V)": "Follow up or answer (Enter = send, Shift+Enter = newline · paste images with Ctrl+V)",
    "이 요청에 이어서 묻거나 답합니다 - 앞선 요청과 답이 함께 세션에 전달됩니다": "Follow up on this request - the earlier request and answer are sent to the session too", "같은 요청을 세션에 다시 보냅니다(답을 달려면 후속 요청)": "Sends the same request to the session again (use Follow up to answer)",
    "후속 요청을 세션에 보냈습니다": "Follow-up sent to the session", "후속 요청을 남겼습니다 - 세션이 연결되면 전달됩니다": "Follow-up saved - delivered once a session connects", "AI 에게 요청": "Ask the AI", "AI 요청": "AI request", "Claude 요청": "Claude request", "Codex 요청": "Codex request", "대상": "Target", "슬라이드 전체에 대한 요청 - 요소나 영역은 메모로(◎ 선택, ✐ 그리기)": "Request for the whole slide - for an element or region, leave a memo (◎ select, ✐ draw)", "요소나 영역마다 따로 요청하려면 ◎ 선택 모드에서 요소를 누르거나 ✐ 그리기 모드에서 영역을 그려 메모를 단 뒤, 아래 바의 [보내기]로 한꺼번에 보낸다": "To ask about a single element or region, click it in ◎ select mode or draw a region in ✐ draw mode to leave a memo, then send them together with [Send] in the bar below", "Codex 에게 요청": "Ask Codex", "＋ 첨부": "＋ Attach", "그림 붙여넣기(Ctrl+V) · 끌어다 놓기 · 파일 고르기": "Paste image (Ctrl+V) · drag and drop · choose file",
    "서버가 AI(claude·codex)를 띄워 편집기 요청을 처리합니다. 터미널 세션(Monitor)과 함께 쓸 수 없습니다.": "The server runs the AI (claude · codex) to handle editor requests. It cannot be used alongside a terminal (Monitor) session.", "서버 재시작으로 세션 종료됨": "session ended by server restart", "유휴로 세션 종료됨": "session ended (idle)", "사용자가 세션 중지": "session stopped by user", "오류로 세션 종료됨": "session ended by error", "요청이 없다.": "No requests.", "이 슬라이드": "This slide", "전체": "All", "완료로 표시": "Mark done", "다시 열기": "Reopen", "이 요청을 지울까요?": "Delete this request?",
    "다듬기": "Polish", "더 길게": "Longer", "더 짧게": "Shorter", "검증": "Verify", "항목 줄이기": "Fewer items", "두 장으로 나누기": "Split into two slides", "글자 크게": "Bigger text", "열 너비 맞추기": "Fit column widths", "설명 다듬기": "Polish descriptions",
    "강조 줄 다시": "Redo highlighted lines", "주석 정리": "Tidy comments", "강조 다시": "Redo emphasis", "문구 바꾸기": "Reword", "색 맞추기": "Match colors", "정렬 맞추기": "Fix alignment", "꾸미기": "Decorate", "크기 맞추기": "Match sizes", "방향 바꾸기": "Change direction",
    "위치 바꾸기": "Move", "이 영역 정리": "Tidy this region", "겹침 해결": "Fix overlaps", "여백 맞추기": "Fix margins", "검사 결과 고치기": "Fix check results",
    "기존 스타일을 유지하며 내용 논리·배치를 다듬어 달라고 세션에 바로 요청": "Ask the session to polish logic and layout while keeping the current style", "이 슬라이드의 검사 결과(겹침·넘침·글자 크기)를 세션에 고쳐 달라고 바로 요청 - 기존 디자인 유지": "Ask the session to fix this slide's check results (overlap, overflow, text size) - keep the design",
    "레이아웃 검사 결과(아래 검사 탭)": "Layout check results (Check tab below)", "레이아웃 검사 - 저장할 때마다 자동": "Layout check - runs on every save", "다시 검사": "Check again", "검사 중…": "Checking…", "문제 없음.": "No problems.", "규칙": "Rule",
    "발표자 노트": "Speaker notes", "이 슬라이드의 발표자 노트 - PPTX 슬라이드 노트로 들어간다": "Speaker notes for this slide - exported as PPTX notes", "개요 - 슬라이드 제목 목록": "Outline - slide titles",
    "슬라이드를 누르면 크게 봅니다": "Click a slide to view it large", "이전 슬라이드 (PageUp)": "Previous slide (PageUp)", "다음 슬라이드 (PageDown)": "Next slide (PageDown)", "다음 ▶": "Next ▶",
    "확대": "Zoom", "축소 (Ctrl+-)": "Zoom out (Ctrl+-)", "확대 (Ctrl+=)": "Zoom in (Ctrl+=)", "확대 (Ctrl+휠)": "Zoom (Ctrl+wheel)", "화면 맞춤 (Ctrl+0)": "Fit to screen (Ctrl+0)", "⤢ 맞춤": "⤢ Fit", "100% 로": "to 100%", "화면 이동": "Pan",
    "최대화 배치": "Maximized layout", "⛶ 최대화": "⛶ Maximize", "🗗 복원": "🗗 Restore", "아래 패널 접기/펴기": "Collapse/expand bottom panel", "오른쪽 패널 접기/펴기 (Ctrl+\\)": "Collapse/expand right panel (Ctrl+\\)", "패널": "Panels", "패널 크기": "Panel size",
    "끌어서 높이 조절 · 두 번 눌러 처음 높이 · ↑ ↓ 키로도(Shift 크게)": "Drag to resize · double-click to reset · or ↑ ↓ keys (Shift = bigger)", "끌어서 폭 조절 · 두 번 눌러 처음 폭 · ← → 키로도(Shift 크게)": "Drag to resize · double-click to reset · or ← → keys (Shift = bigger)",
    "발표 (F5 처음부터 · Shift+F5 또는 Shift+클릭 = 현재 슬라이드부터) - 발표 중 N = 노트·시간, P = 발표자 보기(새 창: 지금·다음 슬라이드·노트·경과 시간, 두 창의 쪽이 함께 움직임), Esc = 끝": "Present (F5 from start · Shift+F5 or Shift+click = from current slide) - N = notes · timer, P = presenter view (new window: current · next slide · notes · elapsed time, both windows stay in sync), Esc = end", "여기서부터 발표": "Present from here", "처음부터 발표 ·": "Present from start ·", "끝": "End",
    "PPTX 내보내기 (편집 가능한 도형)": "Export PPTX (editable shapes)", "PPTX 내보내기 - 글꼴 포함 (PowerPoint 필요)": "Export PPTX with fonts (needs PowerPoint)", "쓴 글꼴 기록 보기 (마지막 내보내기)": "Show fonts used (last export)",
    "글꼴 받기·설치 안내": "Font download & install guide", "글꼴 받기·설치 안내 ↗": "Font download & install guide ↗", "PowerPoint 렌더 미리보기 닫기": "Close PowerPoint render preview", "PowerPoint 렌더 미리보기 (나란히)": "PowerPoint render preview (side by side)",
    "PowerPoint 로 다시 렌더 (Windows)": "Re-render with PowerPoint (Windows)", "PowerPoint 렌더": "PowerPoint render", "다시 렌더": "Re-render", "아직 렌더 없음 - \"다시 렌더\"": "No render yet - \"Re-render\"", "· 렌더 뒤에 편집됨 - 다시 렌더 필요": "· edited after render - re-render needed",
    "만드는 중": "Building", "글꼴 넣는 중": "Embedding fonts", "내보내기 실패:": "Export failed:", "렌더 실패:": "Render failed:", "⬇ 받기": "⬇ Download", "PowerPoint 렌더 완료": "PowerPoint render finished",
    "글꼴 세트": "Font set", "글꼴 설정 보기·수정": "View/edit font settings", "덱 글꼴 세트": "Deck font set", "제목 바꾸기": "Rename title", "덱 이름(id) 바꾸기…": "Rename deck (id)…", "새 덱…": "New deck…", "덱 삭제(휴지통)": "Delete deck (trash)", "덱 제목": "Deck title", "제목을 바꿨습니다": "Title changed",
    "새 덱 이름(파일 이름 - 영문·숫자·-·_)": "New deck name (file name - letters, digits, -, _)", "새 덱 이름(파일 이름 - 영문·숫자·-·_). 요청·기록·첨부·content 도 함께 옮깁니다": "New deck name (file name - letters, digits, -, _). Requests, history, attachments and content move with it",
    "새 덱 만들기(덱 관리: 오른쪽 클릭 메뉴)": "New deck (deck management: right-click menu)", "템플릿 기본": "template default", "(템플릿 기본)": "(template default)", "작업 공간 지정": "workspace-defined", "글꼴 - 지금 세트": "Fonts - current set",
    "글꼴 - 세트의 역할(본문·제목·고정폭) 또는 글꼴 이름": "Font - a role of the set (body, heading, mono) or a font name", "글꼴 - 세트의 역할(본문·제목·고정폭) 또는 글꼴 이름 (역할은 표 본문 셀 · 이름은 모든 칸)": "Font - a role of the set (body, heading, mono) or a font name (a role applies to body cells, a name to all cells)",
    "칸 글꼴 - 역할 또는 글꼴 이름(표 객체로 바뀐다)": "Cell font - a role or a font name (converts to a table object)", "적용 글꼴 · 글꼴 이름 ·": "Applied font · font name ·", "PPTX 는 이 이름 그대로(영문 · 한글 · 기타 모두)": "PPTX uses this name as is (Latin, East Asian and other scripts)",
    "역할(본문 · 제목 · 고정폭) = 본문 셀 전체(머리 행은 항상 본문) · 글꼴 이름 = 머리 행까지 모든 칸. 열마다 역할을 다르게 하려면 아래 열별 글꼴.": "Role (body, heading, mono) = all body cells (the header row is always body) · font name = every cell including the header row. To vary the role per column, use per-column fonts below.",
    "역할별 글꼴": "Fonts by role", "본문 글꼴": "Body font", "제목 글꼴": "Heading font", "글꼴 역할 - 세트의 본문·제목·고정폭 글꼴 중 어느 것을 쓰는지": "Font role - which of the set's body, heading or monospace fonts to use", " · 세트의 이 역할 글꼴 자체가 굵은 서체(굵게 토글과 별개)": " · this role's font in the set is itself a bold face (separate from the Bold toggle)", "작업 공간 글꼴 파일": "Workspace font files", "작업 공간 세트 만들기 (지금 값에서 시작)": "Create workspace set (starting from current values)", "세트 이름": "Set name", "저장하고 이 세트 쓰기": "Save and use this set",
    "글꼴 세트를 바꾸지 못했습니다": "Could not change the font set", "작업 공간 글꼴 세트를 저장했습니다 - PPTX 는 다음 내보내기부터": "Workspace font set saved - applies to PPTX from the next export", "이 PC 에 없음": "not on this PC", "이 작업 공간에서 쓰는 글꼴": "Fonts used by this workspace",
    "단축키": "Shortcuts", "단축키 보기": "Show shortcuts", "편집기 화면 배치 초기화": "Reset editor layout", "덱 설정": "Deck settings", "템플릿·레이아웃 후보와 참고 자료를 미리 보고 검토·승인": "Preview, review and approve template/layout candidates and references",
    "편집기 코드·템플릿(엔진)이 바뀌었습니다. 새로 고침해야 반영됩니다.": "The editor code/templates (engine) changed. Refresh to apply.", "새로 고침": "Refresh", "저장하고 새로 고침": "Save and refresh", "덱을 불러오지 못했습니다": "Could not load the deck",
    "밖에서 바뀐 덱을 다시 불러왔습니다": "Reloaded the deck changed outside", "외부 버전 불러오기": "Load external version", "내 편집으로 덮어쓰기": "Overwrite with my edits", "외부 버전을 불러왔습니다(내 편집은 Ctrl+Z 로 복구)": "Loaded the external version (Ctrl+Z restores my edits)",
    "편집 중에 덱 파일이 밖에서(Claude 등) 바뀌었습니다. 어느 쪽을 남길까요?": "The deck file changed outside (e.g. Claude) while editing. Which version do you want to keep?", "저장하려는 사이 덱 파일이 밖에서(Claude 등) 바뀌었습니다. 어느 쪽을 남길까요?": "The deck file changed outside (e.g. Claude) while saving. Which version do you want to keep?",
    "충돌": "Conflict", "서버 끊김": "Server disconnected", "기록 - 저장할 때마다 남긴 자동 백업으로 되돌리기": "History - revert to automatic backups made on every save", "기록을 읽지 못했습니다": "Could not read history", "기록이 없다.": "No history.",
    "백업이 50개 상한으로 지워져 되돌릴 수 없습니다": "The backup was removed by the 50-backup limit and cannot be restored", "저장 전": "before save", "빌드 전": "before build", "외부 변경 전": "before external change",
    "변경 원장 - 편집기·Claude·빌드·외부의 변경, 출처, 최근 수정 대상, 되돌리기": "Change ledger - changes by the editor, Claude, builds and external edits; source; recently changed items; revert", "모든 변경 - 편집기·Claude·빌드·외부": "All changes - editor · Claude · build · external",
    "최근 수정 대상": "Recently changed", "아직 기록된 변경이 없습니다.": "No changes recorded yet.", "이 필터에 해당하는 변경이 없습니다.": "No changes match this filter.", "원장의 시작": "Start of ledger", "표시": "Show", "숨기기": "Hide", "표시 켜기": "Show marks", "표시 끄기": "Hide marks", "표시 지우기": "Clear marks", "그만 표시": "Stop showing",
    "최근 3개 표시": "Show last 3", "확인함": "Reviewed", "추정": "inferred", "(추정)": "(inferred)", "외부": "External", "협업": "Collaboration", "빌드": "Build", "수정": "Edit", "내 편집이 아닌 변경이 있는 슬라이드 - 변경 탭": "Slide with changes not made by me - Changes tab",
    "현재 편집기에서 수정": "Edited in this editor", "다른 편집기에서 수정": "Edited in another editor", "서버 API 로 저장(정확)": "Saved via server API (exact)", "AI에서 수정, 파일 직접 수정은 추정": "Edited by AI (direct file edits are inferred)", "서버가 꺼진 사이에 바뀜(출처 모름)": "Changed while the server was off (unknown source)",
    "출처를 알 수 없는 변경 - 파일 수동 복사·수정, 서버가 꺼진 사이의 변경": "Change of unknown origin - manual file copy/edit, or changed while the server was off", "출처를 알 수 없는 외부 변경(파일 직접 수정)": "External change of unknown origin (direct file edit)", "정황으로 추정(세션 연결·처리 중 요청)": "Inferred from context (connected session, request in progress)",
    "(바뀐 내용 없음)": "(no changes)", "근거:": "Evidence:", "(내 편집은 기본으로 표시하지 않는다)": "(my own edits are hidden by default)", "변경 표시를 다시 켠다(묶음별 표시 상태는 그대로)": "Turn change marks back on (per-group state is kept)",
    "변경 기록을 보지 않고 작업 - 배지·점선을 모두 감춘다(묶음별 표시 상태는 그대로)": "Work without change marks - hide all badges and dashed outlines (per-group state is kept)", "이 변경 직전 상태로 되돌린다(지금 상태도 기록에 남는다)": "Revert to just before this change (the current state is recorded too)",
    "가장 최근 변경 묶음 3개를 표시한다(내 편집 포함) - 묶음마다 '표시'를 누르는 것과 같다": "Show the 3 most recent change groups (including mine) - same as pressing Show on each", "최근 변경까지 확인한 것으로 - 모든 묶음을 미표시로 바꾼다(묶음마다 '표시'로 다시 볼 수 있다)": "Mark everything up to the latest change as reviewed - hides all groups (Show brings any back)",
    "코드 언어 - 서식 줄 또는 속성 탭에서 바꾼다": "Code language - change it in the format bar or Properties tab", "코드 언어 이름표 표시": "Show code language tag", "캔버스 코드 블록 오른쪽 위 언어 이름표 표시 여부(편집 화면에만, 모든 코드 블록 공통)": "Show the language tag at the top right of code blocks (editor only, all code blocks)",
    "코드를 클립보드에 복사": "Copy code to clipboard", "코드 글자를 클립보드에 복사(줄 번호·색 없이)": "Copy the code text (without line numbers or colors)", "📋 복사": "📋 Copy", "언어": "Language", "언어 찾기 - 이름·별칭": "Find language - name or alias", "언어 찾기 - 예: bash, c#, json, rust": "Find language - e.g. bash, c#, json, rust",
    "입력하면 목록이 좁혀집니다 - 이름·별칭(sh, cs, js, py …)으로 찾기": "Type to narrow the list - by name or alias (sh, cs, js, py …)", "지정 안 함(SQL 색)": "Unset (SQL colors)", "줄 번호": "Line numbers", "시작 번호": "Start number", "강조 줄": "Highlighted lines", "예: 1, 9": "e.g. 1, 9", "예: 2, 13-24 (비우면 전체)": "e.g. 2, 13-24 (empty = all)",
    "코드 왼쪽 줄 번호 열 - 끄면 화면·PPTX 모두 번호 없이": "Line number column - when off, neither the editor nor PPTX shows numbers", "모서리": "Corners", "배경": "Background", "두께(px)": "Thickness (px)", "실선": "Solid", "점선": "Dotted", "파선": "Dashed", "곡선": "Curved", "선 색": "Line color", "점 색": "Dot color",
    "선 모양 - 누를 때마다 바뀜": "Line style - click to cycle", "화살 머리 - 누를 때마다 바뀜": "Arrowhead - click to cycle", "너비": "Width", "높이": "Height", "높이를 줄 수에 맞추기": "Fit height to line count", "행 비율": "Row ratios", "열 비율": "Column ratios", "비우면 고르게 · 예: 44, 46, 70": "Empty = even · e.g. 44, 46, 70",
    "머리": "Header", "머리 글자": "Header text", "머리 면": "Header face", "유형": "Type", "일반": "Normal", "열별 글꼴": "Per-column font", "비우면 위 유형 · 예: body, mono, body": "Empty = type above · e.g. body, mono, body",
    "일반 = 세트의 본문 글꼴 · 코드 = 고정폭(코드) 글꼴 - 본문 셀 전체(머리 행은 항상 본문). 열마다 다르게 하려면 아래 열별 글꼴.": "Normal = the set's body font · Code = monospace (code) font - all body cells (header row is always body). Use per-column font below for a per-column choice.",
    "열마다 body(일반)·mono(코드)·heading(제목 글꼴) - 빈 칸은 위 유형. 머리 행은 항상 본문": "Per column body (normal) · mono (code) · heading (heading font) - blank = type above. Header row is always body", "하위 글자색": "Sub-item color", "하위 크기": "Sub-item size", "항목 간격": "Item spacing", "구분": "Separator", "열 1": "Column 1", "열 2": "Column 2", "실행계획 표": "Plan table", "실행계획 원문 - [[값]] = 경고 강조, [[ok:값]] = 개선 강조 (폭 불변)": "Plan text - [[value]] = warning, [[ok:value]] = improvement (width unchanged)",
    "글머리 - 줄마다 항목, 앞에 공백 두 칸 = 하위 항목(두 칸마다 한 단계 · 5단계까지)": "Bullets - one item per line, two leading spaces = sub-item (one level per two spaces · up to 5 levels)", "표 - 줄 = 행, 칸은 \" | \" 로 구분 (첫 행 = 머리)": "Table - one row per line, cells separated by \" | \" (first row = header)",
    "글자 - **굵게** · ==강조== · [[토큰|색 글자]] · {page}": "Text - **bold** · ==emphasis== · [[token|colored text]] · {page}", "요소를 누르면 위 서식 줄과 여기서 고칠 수 있다. 색은 토큰 이름으로 고른다(색의 의미 유지).": "Click an element to edit it in the format bar above and here. Colors are chosen by token name (keeps their meaning).",
    "assetRoot 기준 경로. 모서리 핸들은 비율 유지.": "Path relative to assetRoot. Corner handles keep the aspect ratio.", "글자 크기(px) - PPT pt = px × 0.75": "Text size (px) - PPT pt = px × 0.75", "PPT 글자 크기 = px × 0.75 pt": "PPT text size = px × 0.75 pt", "PowerPoint 글자 크기": "PowerPoint text size",
    "px · 슬라이드 1280×720": "px · slide 1280×720", "로고 · 쪽번호만": "Logo · page number only", "로고·쪽번호·바닥 경로만 있는 빈 장": "Blank slide with only logo, page number and footer path", "템플릿 기본 항목(로고·쪽번호·바닥 경로)만 - 본문은 직접 추가": "Only template basics (logo, page number, footer) - add the body yourself",
    "유형 = 이 장이 하는 일(목적·구성) - 예시 내용이 채워져 있으니 고쳐 쓰세요.": "Type = what this slide does (purpose and structure) - sample content is filled in; rewrite it.", "누르면 지금 슬라이드 다음에 들어갑니다(Ctrl+Z 로 되돌리기).": "Inserts after the current slide (Ctrl+Z to undo).",
    "누르면 맨 아래(마지막 슬라이드 다음)에 들어갑니다(Ctrl+Z 로 되돌리기). 특정 슬라이드 다음에 넣으려면 그 썸네일 오른쪽 단추 → 아래에 새 슬라이드.": "Inserts at the end (after the last slide; Ctrl+Z to undo). To insert after a specific slide, use that thumbnail's right-click → New slide below.",
    "누르면 지금 슬라이드를 그 유형으로 바꿉니다 - 제목·발표자 노트·슬라이드 id(요청 메모)는 그대로 옮깁니다(Ctrl+Z 로 되돌리기).": "Changes the current slide to that type - title, speaker notes and slide id (request memos) are kept (Ctrl+Z to undo).",
    "보내지 않은 요청 메모": "Unsent request memos", "세션에 보낸 요청(대기)": "Requests sent to the session (waiting)", "그 슬라이드가 지금은 없습니다": "That slide no longer exists", "편집기": "Editor", "덱(장) - 누르면 바뀐다": "Deck - click to switch", "모드": "Mode",
    "모드: 글자를 바로 고치고, 서식 줄로 굵게·색·크기를 바꿉니다. 저장은 자동입니다.": "mode: edit text directly; use the format bar for bold, color and size. Saving is automatic.", "모드: 요소를 눌러 그 자리에 요청 메모를 남깁니다.": "mode: click an element to leave a request memo on it.", "모드: 영역을 그려 요청합니다.": "mode: draw a region to request a change.",
    "이 슬라이드를 다듬어 줘 - 기존 스타일·레이아웃 규칙은 유지하고, 내용 논리·문장 길이·정렬·여백만 정리. 원문(각주 근거)의 의미는 바꾸지 말 것.": "Polish this slide - keep the existing style and layout rules; only tidy logic, sentence length, alignment and margins. Do not change the meaning of the source (footnote evidence).",
    "기록을 보지 않고 작업할 때 모든 표시를 감춥니다": "hides all marks while you work without history", "서버에 연결할 수 없습니다 ": "Cannot reach the server",
    // ---- 글꼴 안내
    "글꼴 받기·설치 안내 — nexa-slide": "Font download & install guide — nexa-slide", "무료": "Free", "무료 글꼴 목록": "Free fonts", "전용": "Custom", "전용(목록 밖)": "Custom (not listed)", "라이선스": "License", "받을 파일": "File to download", "파일 · 설치": "Files · install", "설치": "Install", "설치 방법": "How to install", "설치 없이 보내기": "Send without installing",
    "산세리프": "Sans-serif", "세리프(명조)": "Serif", "서체 관리자": "Font Book", "모든 사용자용으로 설치": "Install for all users", "슬라이드 글꼴은": "Slide fonts are", "역할마다": "per role", "가나다 ABC 123 - 견본 글자": "가나다 ABC 123 - sample text",
    "되도록 아래 목록의 무료 글꼴": "Prefer the free fonts listed below", "(누구나 직접 받아 문서·상업용으로 쓸 수 있는 SIL OFL 등)로 고릅니다. 받는 사람도 같은 글꼴을 구할 수 있어야 같은 모양으로 보입니다.": "(SIL OFL and similar - anyone can download and use them in documents and commercially). Recipients must be able to get the same font to see the same look.",
    "글꼴 파일은 nexa-slide 엔진에 두지 않습니다. 작업 공간": "Font files are never kept in the nexa-slide engine. Put them in the workspace", "에 두고, 글꼴 세트는 작업 공간": "folder, and define font sets in the workspace", "의": "'s", "로 정합니다.": ".",
    "목록에 없는 글꼴(회사 전용 서체 등)은": "Fonts not in the list (company typefaces etc.) are marked", "으로 표시합니다 — 받는 사람이 구할 수 있는지, 배포가 허용되는지 확인하고, 밖으로 보낼 때는": "— check that recipients can get them and that distribution is allowed; when sending outside, use", "내보내기 → PPTX 글꼴 포함": "Export → PPTX with fonts", "을 씁니다.": ".",
    "작업 공간 글꼴 폴더": "workspace font folder", "Windows 기본 글꼴": "Windows built-in font", "포함 편집 가능 포함": "Embeddable (editable)", "Windows 에 기본 설치": "Installed with Windows", "또는": "or", "에 복사.": "and copy.", "PowerPoint 를 다시 연다.": "Reopen PowerPoint.", "프로그램을 다시 연다.": "Reopen the program.",
    "공식 배포처에서 직접 받습니다. \"세트\"는 nexa-slide 기본 글꼴 세트에서 쓰는 글꼴입니다.": "Download directly from the official source. \"Set\" marks fonts used by nexa-slide's built-in font sets.", "받은 zip 을 풀고 굵기별": "Unzip the download and pick the per-weight", "를 고른다(가변 글꼴보다 정적 파일).": "files (static files rather than variable fonts).",
    "파일을 오른쪽 단추 →": "Right-click the file →", "(현재 사용자) 또는": "(current user) or", "PowerPoint·브라우저를 다시 연다.": "Reopen PowerPoint and the browser.", "에 넣은 글꼴은 그 폴더에서": "Fonts placed in", "로 한 번에 설치(관리자 권한 불필요).": "can be installed from that folder in one go (no admin rights).", "글꼴 파일을 두 번 눌러": "Double-click the font file",
    "맑은 고딕·Consolas 는 Windows 기본 글꼴이라 macOS 에는 없다 — 받는 쪽이 macOS 면 무료 글꼴 세트를 쓴다.": "Malgun Gothic and Consolas ship with Windows and are absent on macOS — use a free font set when the recipient is on macOS.", "도 같은 일을 한다.": "does the same.", "— 편집기": "— editor",
    "내보내기 → PPTX 내보내기 — 글꼴 포함": "Export → Export PPTX — with fonts", "(Windows·PowerPoint 필요): 쓴 글자만 PPTX 안에 넣어 받는 사람이 설치하지 않아도 같은 모양으로 본다. 포함 금지(fsType) 글꼴은 들어가지 않는다. 쓴 글꼴은 내보낼 때마다": "(needs Windows and PowerPoint): embeds only the glyphs used, so recipients see the same look without installing. Fonts that forbid embedding (fsType) are skipped. The fonts used are recorded on every export in", "에 기록된다.": ".",
    // ---- 요청 기록·찾기(편집기 요청 탭 [더보기] · 서버 작업 목록)
    "요청 기록": "Request history", "더보기": "More", "최근": "Recent", "최근 24시간에 진행된 요청과 아직 끝나지 않은 요청만 보입니다 - 이전 것은 [더보기]": "Only requests active in the last 24 hours and still-open ones are shown - older ones under [More]",
    "이전 요청까지 모두 찾아보기(편집 화면 위에 뜹니다)": "Browse and search all requests, including older ones (opens over the editor)", "내용·답으로 찾기 - 기본 퍼지(띄어쓰기·한두 글자 차이 허용) · #4 = 슬라이드 4, #4,5,7-10 = 여러 장": "Search text and replies - fuzzy by default (tolerates spacing and a typo or two) · #4 = slide 4, #4,5,7-10 = several slides",
    "대소문자 구분": "Match case", "단어 단위": "Whole word", "정규식": "Regular expression", "찾기 방식 - 기본은 퍼지(띄어쓰기·한두 글자 차이 허용)": "Search mode - fuzzy by default (tolerates spacing and a typo or two)", "정규식 오류:": "Regex error:",
    "상태": "Status", "범위": "Scope", "엔진 변경 요청으로 넘긴 요청 - 관리자 승인·처리·적용 뒤 자동으로 다시 열린다": "Handed to an engine change request - reopened automatically after admin approval, handling and apply",
    // ---- 서식 줄(종류별)
    "도형 종류": "Shape", "차트 종류": "Chart type", "아이콘 종류": "Icon", "점 색(기호 글머리)": "Dot color (symbol bullets)", "줄 높이 · 항목 간격 · 하위 크기": "Line height · item gap · sub size",
    "머리 행 면": "Header fill", "머리 행 글자색": "Header text color", "범례 없음": "No legend", "범례 아래": "Legend bottom", "범례 오른쪽": "Legend right", 
    "대비 색(안쪽 무늬)": "Contrast color (inner marks)", "투명도 % (100 = 그대로)": "Opacity % (100 = as is)", "자르기 % - 왼쪽·위·오른쪽·아래": "Crop % - left · top · right · bottom", "자르기 없음": "No crop",
    "링크 지우기": "Remove link", 
    // ---- 0.21.41 보강 - 런타임 스캔(편집기·시작 페이지 영어 모드)에서 남은 문구. 유형·아이콘·도움말 조각·설치 안내·설정
    "덱 id": "deck id", "전면": "full-bleed", "분위기": "mood", "아래 1/3 어둡게": "darken the lower third", "장소·분위기": "place · mood", "피사체 위쪽": "subject near the top", "카드 사진": "card photos", "인물": "people", "세로 3:4": "portrait 3:4", "줄 단위 톤 통일": "consistent tone per row", "반쪽": "half", "인물·장소": "person · place", "시선이 글 쪽": "gaze toward the text", "가로 띠·카드": "strip · cards", "증거·과정": "evidence · process", "같은 톤": "same tone",
    "글꼴 역할 - 세트의 본문·제목·고정폭 글꼴 중 어느 것을 쓰는지 (표 본문 셀 - 열별 글꼴 colFont 가 없는 열)": "Font role - body, heading or mono font of the set (table body cells - columns without colFont)", "맨 아래에 행 추가": "Add a row at the bottom", "맨 아래 행 지우기": "Remove the bottom row", "맨 오른쪽에 열 추가": "Add a column at the right", "맨 오른쪽 열 지우기": "Remove the rightmost column", "행 × 열": "rows × columns", "위치·크기": "Position · size", "발표 화면에서 누르면 이동(새 탭 또는 슬라이드). PPTX 도 같은 링크": "Click in the presentation to go there (new tab or slide). Same link in PPTX",
    "https://… · #3(슬라이드 번호) · #s07(슬라이드 id)": "https://… · #3 (slide number) · #s07 (slide id)", "링크 - https://… · #3(슬라이드 번호) · #s07(슬라이드 id)": "Link - https://… · #3 (slide number) · #s07 (slide id)", "맨 뒤로 보내기 (Alt+Ctrl+[)": "Send to back (Alt+Ctrl+[)", "맨 뒤로 (Alt+Ctrl+[)": "Send to back (Alt+Ctrl+[)", "맨 앞으로 (Alt+Ctrl+])": "Bring to front (Alt+Ctrl+])", "뒤로 보내기 (Ctrl+[)": "Send backward (Ctrl+[)", "앞으로 가져오기 (Ctrl+])": "Bring forward (Ctrl+])", "맨 앞으로 가져오기 (Alt+Ctrl+])": "Bring to front (Alt+Ctrl+])", "왼쪽 위 셀이 행수×열수를 차지한다. 머리 행도 0행. 겹치면 앞 것만": "The top-left cell spans rows × cols. The header row is row 0. Overlaps keep the first one", "행,열,행수,열수; … (0부터 · 예: 0,0,1,2; 1,1,2,1)": "row,col,rows,cols; … (from 0 · e.g. 0,0,1,2; 1,1,2,1)",
    "글자 상자로 바꾸기 - 항목을 줄로 펼침(하위 항목은 앞에 공백 두 칸)": "Convert to text box - one line per item (sub items start with two spaces)", "항목 글 앞에 직접 적은 번호·기호(1. · a) · ① · - · • …)가 있으면 그것이 먼저 쓰인다": "A number or symbol typed at the start of an item (1. · a) · ① · - · • …) takes precedence", "항목을 줄로 펼친 글자 상자로 바꿉니다(하위 항목은 앞에 공백 두 칸)": "Converts to a text box with one line per item (sub items start with two spaces)", "글머리 목록으로 바꾸기 - 줄마다 항목(앞에 공백 두 칸 = 하위 항목, 글 앞의 번호·기호는 자동 감지)": "Convert to a bullet list - one item per line (two leading spaces = sub item; leading numbers and symbols are detected)", "줄마다 항목인 글머리 목록으로 바꿉니다(앞에 공백 두 칸 = 하위 항목, 글 앞의 번호·기호는 자동 감지)": "Converts to a bullet list with one item per line (two leading spaces = sub item; leading numbers and symbols are detected)", "가.": "a.", "보통": "Regular", "(없음)": "(none)",
    "적용": "Apply", "그라데이션·투명도 (요소 JSON 에서 고침)": "gradient · opacity (edit in the element JSON)", "범례 - 누를 때마다 바뀜 (없음 → 아래 → 오른쪽)": "Legend - cycles on click (none → bottom → right)", "그림 바꾸기 - 새 그림 파일을 올려 이 자리에(폭 유지, 높이는 비율로)": "Replace image - upload a new file into this spot (keeps width, height by ratio)", "새 그림 파일을 올려 이 자리에 바꿔 넣습니다(폭 유지, 높이는 비율로)": "Upload a new image file into this spot (keeps width, height by ratio)", "시계 방향, 중심 기준 - PPT 와 같다": "Clockwise, around the center - same as PPT", "100 = 그대로": "100 = as is", "assetRoot 기준 경로 · 모서리 핸들은 비율 유지": "Path relative to assetRoot · corner handles keep the ratio",
    "mermaid 코드를 고쳐 다시 그립니다(폭 유지)": "Edit the mermaid code and redraw (keeps width)", "자식을 낱개로 되돌립니다 (Ctrl+Shift+G)": "Returns the children to separate elements (Ctrl+Shift+G)", "⧈ 풀기": "⧈ Ungroup", "가운데 정렬": "Center align", "회전 (지금 0°) - 시계 방향, 중심 기준": "Rotate (now 0°) - clockwise, around the center", "자르기 % (왼쪽 · Top · Right · 아래)": "Crop % (left · top · right · bottom)", "자르기 % (왼쪽 · 위 · 오른쪽 · 아래)": "Crop % (left · top · right · bottom)", "Shift/Ctrl+클릭으로 더하거나 빼기 · 빈 곳을 끌어 범위 선택 · Esc 해제. 서식은 그 속성이 있는 요소에만 적용": "Shift/Ctrl+click to add or remove · drag on empty space to box-select · Esc clears. Formatting applies only to elements that have that property",
    "(같게)": "(same)", "색": "Color", "발췌": "Excerpt", "줄 (15~18줄 이내 권장)": "lines (15–18 recommended)", "표 - 줄 = 행, 칸은": "Table - line = row, cells separated by", "로 구분 (첫 행 = 머리)": "(first row = header)", "rows[].cells · depth(들여쓰기) · hl({열 번호:": "rows[].cells · depth (indent) · hl({column:", ") · note(오른쪽 설명) - 아래 JSON 에서 고친다.": ") · note (right-side note) - edit in the JSON below.",
    "(요소 JSON, 색 토큰 또는 #hex 목록). 빈 값·글자는 없는 값.": "(element JSON, list of color tokens or #hex). Empty or text = missing value.", "모르는 언어:": "Unknown language:", "- 목록에서 고르세요": "- pick from the list", "외": "+", "· 영역": "· region", "마지막 진행": "Last activity", "에게 요청": "Request to", "최근 (0)": "Recent (0)",
    "전체 0건": "All 0", "기본 글꼴": "Default fonts", "이 슬라이드만": "This slide only", "편집기가 저장할 때마다·build 로 덮어쓰기 전·밖에서 바뀌기 직전에 남긴 자동 백업이다(최근 50개 - 장기 보관이 아니다). 무엇이 바뀌었는지는 변경 탭. 되돌리면 지금 상태도 기록에 남으므로 다시 돌아올 수 있다(Ctrl+Z 도 가능).": "Automatic backups taken on each editor save, before a build overwrites, and right before an outside change (last 50 - not long-term storage). See the Changes tab for what changed. Restoring also records the current state, so you can come back (Ctrl+Z works too).", "(슬라이드)": "(slide)", "(슬라이드) - 추가": "(slide) - added", "· 서버 꺼진 사이": "· while the server was off", "모양·위치·크기·글자": "shape · position · size · text",
    "서버가 꺼진 사이에 바뀜 - 직전 백업 없음(상세 없음)": "Changed while the server was off - no previous backup (no details)", "글꼴 세트 - 템플릿 기본": "Font set - template defaults", "글꼴 세트 - 작업 공간 지정(nexa-slide.json)": "Font set - workspace-defined (nexa-slide.json)", "명령 팔레트": "Command palette", "에서도 넣을 수 있습니다": "can also insert these", "PPTX 내보내기": "Export PPTX", "PDF 내보내기": "Export PDF", "로고": "Logo",
    "확인 표시": "Check", "닫기 ×": "Close ×", "더하기": "Plus", "오른쪽 화살": "Arrow right", "왼쪽 화살": "Arrow left", "위 화살": "Arrow up", "아래 화살": "Arrow down", "오른쪽 꺾쇠": "Chevron right",
    "왼쪽 꺾쇠": "Chevron left", "재생": "Play", "일시정지": "Pause", "정지": "Stop", "정보": "Info", "확인 원": "Check circle", "취소 원": "Cancel circle", "물음표": "Question",
    "집": "Home", "사람": "Person", "사람들": "People", "메일": "Mail", "폴더": "Folder", "달력": "Calendar", "시계": "Clock", "위치": "Location",
    "말풍선": "Speech bubble", "하트": "Heart", "번개": "Bolt", "찾기": "Search", "깃발": "Flag", "톱니": "Gear", "- 넣기·발표·내보내기·검사를 글자로 찾아": "- find insert · present · export · check by typing", "넣기": "Insert",
    "＋ 추가 패널에서 글자를 치면 바로 걸러짐 ·": "typing in the ＋ Add panel filters at once ·", "= 첫 항목": "= first item", "묶기 ·": "Group ·", "풀기": "Ungroup", "스마트 가이드": "Smart guides", "끌 때 다른 요소의 가장자리·가운데, 슬라이드 가운데에 붙는다(빨간 안내선) ·": "while dragging, snaps to other elements' edges and centers and the slide center (red guides) ·", "= 자유": "= free", "편집 ·": "Edit ·",
    "선택(요청 메모) ·": "Select (request memo) ·", "그리기(영역 메모)": "Draw (region memo)", "+클릭 더하기·빼기 · 빈 곳을 끌어 범위 선택 ·": "+click to add or remove · drag on empty space to box-select ·", "이 장 전체 · 끌기·방향키로 함께 이동 · 서식 줄·속성은 공통 적용 · ✥ = 맞춤·분배·같은 크기": "whole slide · drag or arrow keys move together · format bar and properties apply to all · ✥ = align · distribute · same size", "아래 ⛶ 최대화 = 노트·개요·검사를 오른쪽 아래로 옮겨 슬라이드를 크게 · 🗗 복원 ·": "⛶ Maximize below = move notes · outline · check to the lower right for a larger slide · 🗗 Restore ·", "왼쪽·아래·오른쪽 경계를 끌어 조절 · 두 번 클릭 = 처음 크기 · 슬라이드는 새 영역에 자동 맞춤": "drag the left, bottom and right edges · double-click = initial size · the slide fits the new area", "· 선택이 없을 때 방향키 ·": "· arrow keys when nothing is selected ·", "+휠 ·": "+wheel ·",
    "화면 맞춤 ·": "fit to screen ·", "+끌기 · 가운데 버튼 끌기 · 휠": "+drag · middle-button drag · wheel", "끌기 = 이동(8px 격자,": "drag = move (8px grid,", "= 자유) · 방향키 1px /": "= free) · arrow keys 1px /", "/두 번 클릭 = 글자 편집 ·": "/double-click = edit text ·", "굵게 ·": "Bold ·", "즉시 저장": "save now", "앞으로 ·": "forward ·",
    "뒤로 ·": "backward ·", "맨 앞/맨 뒤": "front/back", "처음부터 ·": "from the start ·", "현재부터 · 발표 중": "from here · while presenting", "노트·시간 ·": "notes · timer ·", "오른쪽 패널 ·": "right panel ·", "선택·메모 닫기 ·": "clear selection · close memo ·", "이 도움말": "this help",
    "아무 곳이나 누르거나 Esc 로 닫기": "Click anywhere or press Esc to close", "시작·도입": "Opening", "메시지": "Message", "근거·데이터": "Evidence · data", "비교·판단": "Compare · decide", "과정·계획": "Process · plan", "사람·사례": "People · cases", "학습·확인": "Learn · check",
    "마무리·부록": "Closing · appendix", "덱을 열고 길을 보여 주는 장": "Slides that open the deck and show the way", "표지 — 제목형": "Cover — title", "덱 제목·부제·발표자로 시작": "Start with the deck title, subtitle and presenter", "표지 — 사진 전면": "Cover — full photo", "장면 하나로 분위기를 먼저": "Set the mood with one scene first", "photo_statement · 사진 자리": "photo_statement · photo placeholder", "진행 순서": "Agenda",
    "시간·담당이 있는 순서": "Sequence with time and owner", "목차": "Contents", "장 목록으로 길 안내": "Guide with a list of chapters", "장 구분": "Section divider", "새 장을 여는 표지": "Cover that opens a new chapter", "질문으로 열기": "Open with a question", "청중이 답을 궁금해하게 만드는 질문 하나": "One question that makes the audience want the answer", "한 장에 하나의 주장·장면": "One claim or scene per slide",
    "핵심 한 문장": "One key sentence", "덱 전체를 꿰는 문장(축)": "The sentence that runs through the deck (axis)", "어두운 전환 문장": "Dark transition statement", "흐름을 끊고 강조하는 쉼표 장": "A pause slide that breaks the flow and emphasizes", "사진 + 한 문장": "Photo + one sentence", "현장 사진 위에 기억할 문장": "A memorable sentence over a field photo", "인용 — 고객·현장의 말": "Quote — customer / field voice", "실명 화자의 한마디로 신뢰": "Trust through a named speaker's words",
    "숫자 하나": "One number", "결론이 되는 숫자 하나와 맥락": "One conclusive number with context", "요약 — 결론 먼저": "Summary — conclusion first", "근거 3개와 결론 수치를 첫 장에": "Three reasons and the conclusive figure on the first slide", "숫자·추이·표로 근거를 보이는 장": "Slides that show evidence with numbers, trends and tables", "KPI 대시보드": "KPI dashboard", "핵심 지표 2~4개를 목표·비교와 함께": "2–4 key metrics with targets and comparisons", "추이 — 선 그래프": "Trend — line chart",
    "시간에 따른 변화·계획 대비·이벤트 전후": "Change over time, vs plan, before/after an event", "막대 비교": "Bar comparison", "항목·기간별 크기 비교": "Compare sizes by item or period", "구성비": "Composition", "전체 안의 비율 비교": "Compare shares of the whole", "숫자 + 근거 차트": "Number + evidence chart", "결론 숫자와 그 추이를 한 장에": "The conclusive number and its trend on one slide", "근거 + 해석 패널": "Evidence + interpretation panel",
    "표·목록 근거 옆에 해석을 고정": "Pin the interpretation next to table or list evidence", "여러 항목을 같은 기준으로": "Several items on the same criteria", "상태 표(신호등)": "Status table (traffic light)", "계획 대비 실적과 상태": "Actual vs plan and status", "범위·민감도": "Range · sensitivity", "추정치를 범위로·기준선과 함께": "Estimates as a range, with a baseline", "깔때기·시장 규모": "Funnel · market size", "단계별로 줄어드는 수(전환·TAM)": "Numbers shrinking by stage (conversion · TAM)",
    "구성비 — 도넛": "Composition — doughnut", "비율 하나를 강조하는 구성비": "Composition that highlights one share", "히트맵·코호트": "Heatmap · cohort", "행×열 값을 색 농도로(코호트·세그먼트×월)": "Row × column values as color intensity (cohort · segment × month)", "선택지를 비교하고 결정을 요청하는 장": "Slides that compare options and ask for a decision", "전후 비교": "Before / after", "바꾸기 전과 후": "Before and after the change", "선택지 비교(추천 강조)": "Option comparison (recommended highlighted)",
    "대안 2~4개 중 추천안": "The recommended one among 2–4 alternatives", "사분면 우선순위": "Quadrant priorities", "효과×실행으로 항목 배치": "Place items by impact × effort", "장단점·대비 카드": "Pros / cons · contrast cards", "두세 가지를 나란히 대비": "Contrast two or three side by side", "결정 요청": "Decision request", "무엇을·누가·언제까지 결정": "What, who and by when to decide", "리스크·이슈와 요청": "Risks · issues and asks",
    "상황·영향·요청·담당·기한": "Situation · impact · ask · owner · due", "가격·패키지": "Pricing · packages", "등급별 값과 포함 항목": "Price and inclusions per tier", "순서·일정·구조를 보여 주는 장": "Slides that show order, schedule and structure", "단계 흐름": "Step flow", "화살표로 잇는 순서": "Sequence joined by arrows", "마일스톤": "Milestones", "날짜가 있는 주요 시점": "Key moments with dates",
    "로드맵 Now·Next·Later": "Roadmap Now · Next · Later", "시기별 할 일 묶음": "Work grouped by period", "간트": "Gantt", "기간×작업 일정": "Period × task schedule", "시간표": "Timetable", "일자×시간 칸": "Day × time cells", "큰 번호 단계·요점": "Big-number steps · points", "세 가지 원인·요청·교훈을 번호로": "Three causes, asks or lessons, numbered",
    "이슈·지표 트리": "Issue · metric tree", "하나를 갈래로 나눠 원인·구성 보기": "Branch one thing into causes or parts", "구조도": "Structure diagram", "시스템·관계도(Mermaid)": "System · relationship diagram (Mermaid)", "사람·사례·현장으로 설득하는 장": "Slides that persuade with people, cases and the field", "팀·인물 카드": "Team · people cards", "사람 2~4명 소개": "Introduce 2–4 people", "people_cards · 사진 자리": "people_cards · photo placeholder",
    "인물·대상 소개(사진+글)": "Person / subject intro (photo + text)", "한 사람·한 대상을 깊게": "One person or subject in depth", "photo_text · 사진 자리": "photo_text · photo placeholder", "사례 제시": "Case presentation", "사례와 생각해 볼 질문": "A case and a question to consider", "사례 판단(선택지)": "Case judgment (choices)", "사례를 보고 A~D 중 판단": "Judge A–D from the case", "사진 도판": "Photo plates",
    "현장·결과물 사진 여러 장": "Several field or deliverable photos", "photo_plates · 사진 자리": "photo_plates · photo placeholder", "개념·풀이·실습·확인 문제": "Concept · worked example · practice · check", "개념 설명": "Concept", "핵심 개념 글머리": "Key concept bullets", "단계별 풀이": "Step-by-step solution", "문제 → 단계 → 답, 규칙·함정": "Problem → steps → answer, rules and pitfalls", "확인 문제": "Check question",
    "보기 4개로 이해도 확인": "Check understanding with four choices", "실습": "Practice", "실습 과제와 단계": "Practice task and steps", "코드 설명": "Code walkthrough", "코드와 실행 계획": "Code and execution plan", "정리·다음 행동·근거·질의응답": "Wrap-up · next actions · sources · Q&A", "정리": "Wrap-up", "기억할 것": "What to remember",
    "다음 행동·부탁": "Next actions · asks", "누가 무엇을 언제까지": "Who does what by when", "참고문헌·출처": "References · sources", "근거 목록과 쓴 장": "List of sources and where used", "예상 질문(부록)": "Anticipated questions (appendix)", "질문·답·근거를 미리": "Questions, answers and evidence in advance", "문서 끝": "End of document", "누르면 맨 아래(마지막 슬라이드 다음)에 들어갑니다(Ctrl+Z 로 되돌리기). 특정 슬라이드 다음에 넣으려면 그 썸네일 오른쪽 단추 → 아래에 새 슬라이드. 유형 = 이 장이 하는 일(목적·구성) - 예시 내용이 채워져 있으니 고쳐 쓰세요.": "Click to add at the end (after the last slide; Ctrl+Z to undo). To insert after a specific slide, use that thumbnail's right-side button → New slide below. Type = what this slide does (purpose · structure) - sample content is filled in, so edit it.",
    "누르면 지금 슬라이드 다음에 들어갑니다(Ctrl+Z 로 되돌리기). 유형 = 이 장이 하는 일(목적·구성) - 예시 내용이 채워져 있으니 고쳐 쓰세요.": "Click to insert after the current slide (Ctrl+Z to undo). Type = what this slide does (purpose · structure) - sample content is filled in, so edit it.", "본문·제목 겸용 한글 산세리프. modern 세트의 본문.": "Korean sans-serif for body and headings. Body font of the modern set.", "public/static/Pretendard-*.otf (굵기별 정적 파일 — PowerPoint 는 가변 글꼴의 굵기를 제대로 못 쓴다)": "public/static/Pretendard-*.otf (static files per weight — PowerPoint cannot use variable-font weights properly)", "구글·어도비 공동 한글 산세리프. 굵기 다양.": "Korean sans-serif by Google and Adobe. Many weights.", "한글 명조(세리프) — 에디토리얼·이야기형 제목.": "Korean serif — editorial and story-style headings.", "나눔고딕": "Nanum Gothic", "네이버 나눔 글꼴. 오래 쓰여 호환성이 좋다.": "Naver Nanum font. Long in use, well supported.", "나눔명조": "Nanum Myeongjo",
    "나눔 명조.": "Nanum serif.", "나눔스퀘어": "Nanum Square", "각진 제목용 산세리프.": "Angular sans-serif for headings.", "기술 문서·보고서 톤.": "Technical document and report tone.", "숫자·영문이 단정한 UI 산세리프.": "UI sans-serif with tidy digits and Latin.", "코드(라틴). modern 세트의 코드.": "Code (Latin). Code font of the modern set.", "코드 안의 한글(고정폭, 한글 2칸). modern 세트.": "Korean inside code (monospace, Hangul = 2 cells). modern set.", "default 세트. Windows 에만 있다 — macOS 에서 PPTX 를 열면 다른 글꼴로 바뀐다(받는 쪽이 macOS 면 무료 글꼴 권장).": "default set. Windows only — opening the PPTX on macOS substitutes another font (prefer a free font if the recipient uses macOS).",
    "default 세트의 코드.": "Code font of the default set.", "맑은 고딕": "Malgun Gothic", "문서 폴더:": "Documents folder:", "· 기본:": "· default:", "환경변수 NEXA_SLIDE_PROJECTS 가 지정되어 있어 그 값이 먼저 쓰입니다.": "The NEXA_SLIDE_PROJECTS environment variable is set, so that value takes precedence.", "/w/<이름>/": "/w/<name>/", "로그인됨": "signed in", "로그인 안 됨": "not signed in",
    "세션 시작 창에서 세션마다 켭니다. git 기록은 이 PC 의 git 사용자로 커밋하고, push 는 이 PC 의 자격 증명으로 원격에 보냅니다. 강제 push·reset --hard·clean·rebase·config·remote·git -C 는 켜도 막혀 있습니다. 작업 공간 설정에 false 를 두면 그 작업 공간에서는 꺼집니다.": "Enabled per session in the start dialog. git commits use this PC's git user, and push sends to the remote with this PC's credentials. Force push, reset --hard, clean, rebase, config, remote and git -C stay blocked even when on. Setting false in a workspace's settings turns it off there.", "내용을 먼저 고르세요 - 내용을 바꾸면 어울리는 템플릿으로 자동으로 바뀝니다(그 뒤 템플릿만 따로 바꿀 수 있고, 템플릿을 바꿔도 내용은 바뀌지 않습니다).": "Pick the content first - changing it switches to a matching template automatically (you can then change the template alone; changing the template never changes the content).", "내용(시작용 구성)을 고르면 그 내용에 어울리는 템플릿으로 바뀝니다 - 템플릿은 그 뒤에 바꿔도 됩니다(내용은 그대로)": "Picking content (a starter) switches to a matching template - you can change the template afterwards (content stays)", "템플릿을 바꿔도 내용은 그대로입니다": "Changing the template keeps the content", "내용을 고르면 어울리는 템플릿으로 자동으로 바뀝니다 - 템플릿은 그 뒤에 따로 골라도 됩니다(템플릿을 바꿔도 내용은 그대로).": "Picking content switches to a matching template automatically - you can then pick a template separately (changing the template keeps the content).", "← → 키로 넘깁니다": "← → keys to move", "명령은 이 PC 의 실제 경로로 채워져 있습니다. 어느 OS 든": "The commands are filled with this PC's real paths. On any OS,", "(없으면": "(if missing,",
    "1. 엔진(제작 도구) 저장소 —": "1. Engine (authoring tool) repo —", "서버 작업(엔진 요청 큐)을 이 PC 에서 연 Claude Code 세션(터미널·VS Code)에 맡기기 — 엔진 저장소에서 연 세션에 한 줄(명령 파일": "Hand server work (the engine request queue) to a Claude Code session opened on this PC (terminal · VS Code) — one line in a session opened in the engine repo (command file", "는 저장소에 포함 · 서버 작업 세션은 하나뿐 · 작업은 worktree": "is in the repo · only one server-work session · work happens in the worktree", "① 이 PC 의 엔진 위치를 알려 줍니다(": "① Tell it where the engine is on this PC (", "가 있으면 생략 —": "skip if present —", "을": "", "로 복사해 적어도 됩니다):": "may be copied in instead):", "② 실행기와 세션 파일을 이 엔진 판에 맞춥니다 — 없으면": "② Update the launcher and session files to this engine build — if missing, creates",
    "(슬래시 명령)·": "(slash commands) ·", "(세션 훅·권한)·": "(session hooks · permissions) ·", "항목을 자동으로 만듭니다(있는 것은 그대로):": "entries automatically (existing ones are kept):", "④ 그 폴더(CLI) 또는 저장소 루트(VS Code 는 보통 여기)에서 연 Claude Code 세션에 한 줄 — 이 작업 공간의": "④ One line in a Claude Code session opened in that folder (CLI) or the repo root (VS Code usually) — this workspace's", "슬라이드 세션": "slides session", "(편집기 요청 처리) 또는": "(handles editor requests) or", "세션으로 연결(②가 명령 파일을 둠 · 이미 웹 세션이 맡고 있으면 먼저 [세션 중지]):": "session (② installs the command files · if a web session already holds it, [Stop session] first):", "슬래시 명령 없이 직접(Monitor):": "Directly without a slash command (Monitor):",
    "저장소 주인이": "If the repo owner commits", "을 커밋해 두면 clone 받은 사람은 ①만 하면 됩니다.": ", anyone who clones only needs ①.", "은 PC 별 파일이라 커밋하지 않습니다(.gitignore).": "is per-PC and is not committed (.gitignore).", "- 그 세션에": "- in that session, type", "한 줄을 입력하면 된다(엔진 저장소·작업 공간·그 저장소 루트에서 연 세션 - 세션이 큐 감시를 띄우고 요청이 오면 엔진 worktree 에서 처리한다. 작업 공간 자체의 슬라이드 세션은": "on one line (a session opened in the engine repo, a workspace or its repo root - the session starts watching the queue and handles requests in the engine worktree. A workspace's own slides session is", "). 명령 파일이 없는 옛 작업 공간은": "). For an older workspace without the command file, run", "(자세한 명령은 머리의": "(details under the header's", "직접 띄우려면 엔진 worktree 를 연 세션에서 아래 명령을": "To start it directly, run the command below in a session opened in the engine worktree with",
    "로 실행하면 이 카드가 \"수동 세션\"이 되고 처리할 요청이 그 세션에 알림으로 간다(웹 엔진 세션과 동시에는 안 됨).": "- this card becomes \"manual session\" and requests are delivered to that session as notifications (not together with a web engine session).", "관리자만 사용자를 추가·삭제하고 역할(관리자 지정)을 바꿀 수 있습니다. 비밀번호 초기화는 임시 비밀번호를 정해 주면 그 사용자가 다음 로그인에서 바꿉니다.": "Only admins add or remove users and change roles (grant admin). To reset a password, set a temporary one; the user changes it at the next sign-in.", "계정은 이 PC 의 사용자 설정 폴더": "Accounts live only in this PC's user settings folder", "에만 있습니다(저장소에 들어가지 않음). 관리자를 모두 잃었으면 그 파일을 지우면 최초 설정으로 돌아갑니다.": "(not in the repo). If every admin is lost, delete that file to return to initial setup.", "관리자만 사용자를 추가·삭제하고 역할(관리자 지정)을 바꿀 수 있습니다. 비밀번호 초기화는 임시 비밀번호를 정해 주면 그 사용자가 다음 로그인에서 바꿉니다.\n      계정은 이 PC 의 사용자 설정 폴더": "Only admins add or remove users and change roles (grant admin). To reset a password, set a temporary one; the user changes it at the next sign-in.\n      Accounts live only in this PC's user settings folder", "만듦": "created", "갱신": "updated", "답": "Reply",
    "검증 ·": "Verified ·", "엔진 변경 요청이 없습니다": "No engine change requests", "읽지 못했습니다": "Could not load", "처리하지 못했습니다": "Could not process",
    // ---- 편집기 - 남은 글
    "세션 연결 없음 ▾": "No session ▾", "세션 연결됨 ▾": "Session connected ▾", "세션 연결 없음. 눌러서 웹 세션을 시작하거나, 터미널 세션에서 watch_requests.py --stream 을 Monitor 로 실행하면 연결된다": "No session. Click to start a web session, or run watch_requests.py --stream with Monitor in a terminal session to connect",
    "내보내기 - PPTX · PowerPoint 렌더 미리보기": "Export - PPTX · PowerPoint render preview", "최대화 배치 - 노트·개요·검사를 오른쪽 아래로 옮기고 가운데를 슬라이드에 (Ctrl+Shift+M)": "Maximized layout - move notes/outline/check to the bottom right and give the center to the slide (Ctrl+Shift+M)",
    "원래 배치로 - 노트·개요·검사를 다시 아래로 (Ctrl+Shift+M)": "Original layout - notes/outline/check back to the bottom (Ctrl+Shift+M)", "(덱 기본)": "(deck default)", "모드에서 요소를 누르거나 ✐": "mode, click an element, or in ✐", "모드에서 영역을 그려 메모를 단 뒤, 아래 바의": "mode draw a region to leave a memo, then send them together with",
    "로 한꺼번에 보낸다. 슬라이드 전체 요청은 여기에.": "in the bar below. Whole-slide requests go here.", "설명 보기/숨기기": "Show/hide description", "build_deck 으로 content 에서 덱을 다시 만든 변경": "Change from rebuilding the deck from content with build_deck", "이 묶음의 변경을 썸네일 배지·캔버스 파란 점선으로 그만 표시": "Stop marking this group's changes with thumbnail badges and blue dashed outlines",
    "닫기 (Esc)": "Close (Esc)", "덱 전체": "Whole deck", "이 서버의 작업 공간": "This server's workspace", "Studio 로": "To Studio",
    // ---- 시작 페이지 - 남은 글
    "템플릿과 작성 방향, 자료를 간단히 적고": "Briefly note the template, direction and materials, then choose", "내용을 둘 폴더·저장소": "the folder/repo for the content", "를 먼저 정합니다. 제작 도구(엔진)와 만든 슬라이드는 서로 다른 폴더에 있습니다.": "first. The tool (engine) and the slides you make live in different folders.",
    "예: 2026 하반기 S&OP 교육": "e.g. 2026 H2 S&OP training", "고른 템플릿과 시작용 내용으로 만든 슬라이드를 미리 봅니다": "Preview slides built from the chosen template and starter content", "예: 신규 담당자가 수요계획 화면을 혼자 쓸 수 있게": "e.g. so a new planner can use the demand-planning screen alone", "예: 현업 계획 담당자 20명, SQL 초급": "e.g. 20 business planners, SQL beginners",
    "분량·구성·말투·강조할 점 - 예: 3시간 강의, 장마다 실습 1개, 용어는 표준 용어로": "Length, structure, tone, emphasis - e.g. 3-hour lecture, one exercise per chapter, standard terminology", "한 줄에 하나 - 파일 경로, 웹 주소, 메모": "One per line - file path, URL, note", "적은 내용은 작업 공간의": "What you write is saved in the workspace's", "에 남습니다. Claude 세션이 초안을 쓸 때 먼저 읽습니다.": ". The Claude session reads it first when drafting.",
    "지정한 폴더를 저장소 관리 기준 폴더(루트)로 씁니다 - 기초 자료 수집·정리와 관련 소스 개발은 여기서 자유롭게 하고, 슬라이드(최종 산출물)는 아래 작업 공간 폴더에 만듭니다. 루트에는 안내": "The chosen folder becomes the repo root - collect and organize source material and develop related code freely there; slides (the deliverable) go in the workspace folder below. Only the guide", "만 두고 이미 있는 파일은 건드리지 않습니다.": "is placed in the root; existing files are left alone.",
    "예: my-talk": "e.g. my-talk", "저장소 루트 아래 이 이름의 폴더에 슬라이드(작업 공간)를 만듭니다 - 예:": "Creates the slides (workspace) in a folder of this name under the repo root - e.g.", "자동 (5600)": "auto (5600)", "비우면 이 PC 에서 비어 있고 다른 작업 공간이 쓰지 않는 포트를 고릅니다.": "Leave empty to pick a port that is free on this PC and unused by other workspaces.",
    "위 버튼과 똑같은 작업 공간을 터미널에서 만듭니다(브리프·빌드·초안 요청·최근 작업 등록 포함). 위에서 고친 값이 바로 반영됩니다.": "Creates the same workspace from a terminal (brief, build, draft request, recent-work entry). Values edited above are reflected immediately.", "끝낼 때는 ② 의": "To stop, run ② with", "를": "replaced by", "으로 바꿔 실행합니다. 다음부터는 ② 만 실행하면 됩니다.": ". From then on, only ② is needed.",
    "예: 표 레이아웃에 각주 칸 추가": "e.g. add a footnote slot to the table layout", "설정 포트(nexa-slide.json · nexa-slide.local.json)": "Configured port (nexa-slide.json · nexa-slide.local.json)", "웹 세션 시작(서버가 꺼져 있으면 먼저 띄움)": "Start a web session (starts the server first if it is off)", "이 작업 공간의 웹 세션 중지(실행 중 턴도 끝낸다)": "Stop this workspace's web session (ends a running turn too)",
    "다섯 단계로 작성 흐름을 익힙니다. 직접 따라 해 보려면": "Learn the workflow in five steps. To follow along, open", "를 열어 같은 화면에서 해 보세요.": "and try it on the same screen.", "작업 공간을 정한다": "Choose a workspace", "제작 도구(nexa-slide 엔진)는 내용을 자기 폴더에 두지 않습니다. 제작마다 작업 공간 폴더를 하나 만듭니다.": "The tool (nexa-slide engine) keeps no content in its own folder. Each production gets one workspace folder.",
    "기본 위치: 문서 폴더 아래": "Default location: under the Documents folder,", "고른 폴더는 저장소 관리 기준 폴더(루트)입니다: 기초 자료를 모아 정리하고 필요하면 관련 소스도 개발합니다(구조 자유). 슬라이드는 그 자료를 근거로": "The chosen folder is the repo root: gather and organize source material and develop related code if needed (any structure). Slides are made from that material in", "에서 만듭니다. 루트에는 폴더를 만들지 않고": ". No folders are created in the root; only", "(개념·서버 실행)와, 없을 때만": "(concepts, running the server) and, if missing,", "를 둡니다.": "are placed.",
    "이미 있는 저장소에 붙이려면 \"폴더·저장소 지정\"으로 그 저장소를 고르고 하위 폴더는 비웁니다. 내용이 그 저장소의 git 이력으로 관리됩니다.": "To attach to an existing repo, choose it with \"Choose folder / repo\" and leave the subfolder empty. Content is then managed by that repo's git history.", "작업 공간(": "Workspace (", ") 구성:": ") layout:", "(포트·템플릿 선택) ·": "(port, template) ·", "(실행기 -": "(launcher -", "(내용 원본) ·": "(content source) ·", "(편집 대상) ·": "(what you edit) ·", "(그림) ·": "(images) ·", "(작성 방향)": "(direction)",
    "템플릿을 고르고 방향을 적는다": "Pick a template and write the direction", "색·글꼴·글자 크기는 엔진의": "Colors, fonts and sizes live in the engine's", "에 있고, 작업 공간은 이름만 고릅니다. 목적·대상·작성 방향·참고 자료를 적어 두면 Claude 세션이 초안을 쓸 때 기준으로 씁니다.": "; the workspace only picks a name. Purpose, audience, direction and materials you write down guide the Claude session when drafting.", "자료에 없는 내용은 지어내지 않고 확인 질문으로 남깁니다.": "Nothing absent from the materials is invented - it is left as a question.",
    "Studio 에서 고친다": "Edit in Studio", "탭: 겹침·넘침·최소 글자 크기·슬라이드 밖을 알려 줍니다.": "tab: reports overlaps, overflow, minimum text size and off-slide elements.", "Claude 세션에 요청한다": "Ask the Claude session", "작업 공간 폴더에서 Claude Code 세션을 열고 요청 감시를 겁니다(작업 공간의": "Open a Claude Code session in the workspace folder and start watching requests (the command is in the workspace's", "에 명령이 있습니다).": ").", "를 Monitor 로 실행": "run with Monitor",
    "머리줄 칩이 \"세션 연결됨\"이 되면, 남긴 메모를 \"요청 N개 보내기\"로 보냅니다. 처리 결과와 답변은 요청 탭에 돌아옵니다.": "Once the header chip says \"Session connected\", send your memos with \"Send N requests\". Results and replies come back in the Requests tab.", "발표하고 내보낸다": "Present and export", "현재 슬라이드부터 · 발표 중": "from the current slide · while presenting",
    "\"내보내기\"로 편집 가능한 PPTX 를 만듭니다(Windows 에 PowerPoint 가 있으면 렌더 미리보기도).": "\"Export\" makes an editable PPTX (with a render preview when PowerPoint is on Windows).", "잘못 고쳤으면 \"기록\"에서 저장 시점으로 되돌립니다(자동 백업 50개).": "If something went wrong, revert to a save point from \"History\" (50 automatic backups).",
    "엔진에 들어 있는 예제 덱으로 Studio 의 기능을 직접 눌러 봅니다. 예제는 엔진 폴더에서 바로 열지 않고, 기준 폴더에 복사본을 만들어 엽니다(처음 한 번).": "Try Studio's features on the example deck bundled with the engine. It is not opened from the engine folder; a copy is made in the projects root (once).", "레이아웃 여러 종(표지 · 글머리 · 표 · 코드 · 비교 · 정리 · 끝)과 발표자 노트": "Several layouts (cover · bullets · table · code · comparison · summary · end) and speaker notes",
    "편집 · 선택 · 그리기 모드, 서식 줄, 실행 취소": "Edit · Select · Draw modes, format bar, undo", "요청 메모 남기기와 보내기, 세션 연결 칩": "Leaving and sending request memos, session chip", "레이아웃 검사 탭, 발표(F5), PPTX 내보내기, 기록으로 되돌리기": "Layout check tab, Present (F5), PPTX export, revert from History", "데모 폴더는 마음껏 고쳐도 됩니다. 처음 상태로 돌리려면 데모 폴더를 지우고 다시 여세요.": "Feel free to change the demo folder. To reset, delete it and open the demo again.",
    "디자인(색 · Font · 글자 크기 · 검사 기준)은 엔진의 템플릿에 있습니다. 작업 공간은 템플릿 이름만 고르고 디자인을 따로 두지 않습니다.": "Design (colors, fonts, sizes, check rules) lives in the engine's templates. A workspace only picks a template name and keeps no design of its own.", "디자인(색 · 글꼴 · 글자 크기 · 검사 기준)은 엔진의 템플릿에 있습니다. 작업 공간은 템플릿 이름만 고르고 디자인을 따로 두지 않습니다.": "Design (colors, fonts, sizes, check rules) lives in the engine's templates. A workspace only picks a template name and keeps no design of its own.",
    "구성 예시가 들어 있는 시작 내용입니다. 새로 만들 때 \"시작용 내용\"에서 고릅니다.": "Starter content with example structures. Choose it under \"Starter content\" when creating.", "참고할 슬라이드·발표 사이트를 등록해 두고 둘러봅니다. 목록은 이 PC 의 사용자 설정에 저장됩니다(엔진·작업 공간 밖).": "Register slide and presentation sites to reference. The list is saved in this PC's user settings (outside the engine and workspaces).", "메모(선택)": "Note (optional)", "이동": "Go",
    "고른 폴더가 저장소 루트가 되고 작업 공간은 그 아래 slides/ 에 만듭니다.": "The chosen folder becomes the repo root; the workspace is created under its slides/.", "로 직접 띄우는 방식은 둘 다 그대로입니다.": "still works either way.", "작업 공간 설정(": "Workspace settings (", ")과 세션 시작 창의 선택이 이 값보다 우선합니다. 비우면 기본(claude · opus).": ") and the choice in the start dialog take precedence. Empty = default (claude · opus).", "(계정에서 쓸 수 있는 모델 ID)": "(model IDs available to the account)", "내용": "Details",
    "켜면 여러 작업 공간을 포트 하나(이 페이지의 포트)로 함께 씁니다. 작업 공간 서버는 뒤에서 따로 돌고(설정 포트가 쓰는 중이면 빈 포트로), 이 서버가 요청을 넘깁니다.\n      끄면 예전처럼 그 작업 공간 서버의 포트로 바로 이동합니다.": "When on, several workspaces share one port (this page's). Workspace servers run separately behind it (on a free port if the configured one is busy) and this server relays requests.\n      When off, you are sent straight to the workspace server's port as before.",
    "디자인 기준": "Design guide", "아카이브 - 종이 미색·테라코타": "Archive - paper cream · terracotta", "블루프린트 - 도면 청록·주황": "Blueprint - drafting teal · orange", "결정 요청 - 차콜·딥 틸": "Brief - charcoal · deep teal", "에디토리얼 - 미색·명조·진홍": "Editorial - cream · serif · crimson", "포레스트 - 숲녹색·크림·테라코타": "Forest - forest green · cream · terracotta",
    "그래파이트 - 흰 바탕·회색 단계·검정": "Graphite - white · grays · black", "케이스북 - 크림·테라코타·어두운 사진": "Casebook - cream · terracotta · dark photo", "일렉트릭 - 흰 바탕·전기 파랑 하나": "Electric - white · one electric blue", "키노트 - 어두운 무대·금색": "Keynote - dark stage · gold", "강의 교재 — Material v2": "Lecture — Material v2", "강의 교재 — 큰 글자(일괄 확대)": "Lecture — large text (scaled up)", "원장 - 크림·남색·금색": "Ledger - cream · navy · gold", "공지·온보딩 - 밝은 오렌지": "Notice · onboarding - bright orange",
    "RFP·제안 - 인디고·골드": "RFP · proposal - indigo · gold", "일정·로드맵 - 차분한 블루": "Schedule · roadmap - calm blue", "시그널 - 노랑·검정·빨강": "Signal - yellow · black · red", "스위스 - 흰 바탕·빨강 하나": "Swiss - white · one red",
    "이사회·경영 결정 요청 (11장)": "Board / executive decision request (11 slides)", "사례 연구·회고 이야기 (12장)": "Case study · retrospective story (12 slides)", "수업·학생 발표 (12장)": "Class · student presentation (12 slides)", "컨설팅·문제 해결 (16장)": "Consulting · problem solving (16 slides)", "투자 유치 피치 (13장)": "Investor pitch (13 slides)", "IR·재무 브리핑 (12장)": "IR · finance briefing (12 slides)",
    "강의 교안 (3일 과정)": "Lecture course (3-day)", "강의·교안(이론·이공계) (14장)": "Lecture (theory · STEM) (14 slides)", "마케팅 캠페인·브랜드 (12장)": "Marketing campaign · brand (12 slides)", "사내 공지·온보딩 (10장)": "Internal notice · onboarding (10 slides)", "정기 업무 보고(주간·월간·QBR) (12장)": "Periodic report (weekly · monthly · QBR) (12 slides)", "공공·정책·연구 지원 (15장)": "Public · policy · research funding (15 slides)",
    "리서치·리뷰 보고서 (16장)": "Research · review report (16 slides)", "RFP 제안요청서 요약 - 발주자용 (12장)": "RFP summary - for issuers (12 slides)", "RFP 응답 제안서 - 응답자용 (14장)": "RFP response proposal - for bidders (14 slides)", "B2B 영업·제안서 (16장)": "B2B sales · proposal (16 slides)", "일정·로드맵 (7장)": "Schedule · roadmap (7 slides)", "프로젝트 회고·사례 이야기 (12장)": "Project retrospective · case story (12 slides)",
    "전략·연례 계획 (17장)": "Strategy · annual plan (17 slides)", "강연·이야기·포트폴리오 (11장)": "Talk · story · portfolio (11 slides)", "직무·자격 교육 (15장)": "Job · certification training (15 slides)",
    // ---- 템플릿 · 시작용 내용 (template.json · starter.json 의 label · description — 키는 원문 그대로)
    "사례집·회고·여행·실기 교육·이야기. 오래된 종이 같은 미색 바탕, 테라코타 강조, 명조 제목, 사진 도판(템플릿 검토 승인 gs-tpl-archive — 이전 story 대체).": "Case books · retrospectives · travel · hands-on training · stories. Old-paper ivory background, terracotta accent, serif titles, photo plates (approved in template review gs-tpl-archive — replaces the former story).",
    "기술·제조·인프라·설계 검토. 도면 미색 바탕, 청록 주색과 주황 보조, 각진 모서리(템플릿 검토 승인 gs-tpl-blueprint).": "Technology · manufacturing · infrastructure · design reviews. Drawing-ivory background, teal primary with orange secondary, square corners (approved in template review gs-tpl-blueprint).",
    "1~2장 요약·경영진 결정 요청용. 차콜 바탕 글자에 딥 틸 강조 한 색, 결론 배너와 결정 띠가 눈에 먼저 들어오게.": "1–2 slide summaries and executive decision requests. Charcoal text with a single deep-teal accent, so the conclusion banner and decision strip are seen first.",
    "리서치·케이스·보고서·제안 논지. 미색 바탕, 짙은 남색 글자, 진홍 강조 하나, 명조 제목, 고정폭 라벨, 검정 결론 띠(템플릿 검토 추천 gs-tpl-editorial).": "Research · cases · reports · proposal arguments. Ivory background, dark navy text, one crimson accent, serif titles, monospace labels, black conclusion strip (recommended in template review gs-tpl-editorial).",
    "ESG·연례 보고·워크숍·비영리. 크림 바탕, 숲녹색 주색, 테라코타 보조, 명조 제목, 큰 장식 쪽 번호(템플릿 검토 추천 gs-tpl-forest).": "ESG · annual reports · workshops · non-profits. Cream background, forest-green primary, terracotta secondary, serif titles, large decorative page numbers (recommended in template review gs-tpl-forest).",
    "사내 정리 문서·디자인 시스템·내부 보고. 흰 바탕, 검정 글자, 강조색 없이 회색 단계와 검정 굵기만, 가는 회색 선 구획, 큰 검정 숫자, 모서리 없음(템플릿 검토 승인 참고 덱 101 minimalist-content-cleanup-deck).": "Internal summaries · design systems · internal reports. White background, black text, no accent color — only gray steps and black weights, thin gray dividers, large black numbers, no corners (approved in template review, reference deck 101 minimalist-content-cleanup-deck).",
    "캠페인·프로젝트 사례집, 실행물 도판, 성과 회고. 따뜻한 크림 바탕, 갈색 먹 글자, 테라코타 강조 하나, 굵은 고딕 제목, 고정폭 키커, 어두운 사진 표지·마감 패널, 거대 흐린 쪽번호(템플릿 검토 승인 참고 덱 024 campaign-case-study-deck).": "Campaign and project case books, deliverable plates, results retrospectives. Warm cream background, brown-black text, one terracotta accent, bold sans titles, monospace kickers, dark photo cover and closing panels, huge faint page numbers (approved in template review, reference deck 024 campaign-case-study-deck).",
    "캠페인·전략 기획안, 브리프, 주장+숫자 근거. 흰 바탕, 먹색 글자, 전기 파랑 강조 하나(숫자·키워드·선), 굵은 고딕 두 줄 제목, 고정폭 키커, 어두운 표지·결정 요청, 모서리 없음(템플릿 검토 승인 참고 덱 025 campaign-strategy-deck).": "Campaign and strategy plans, briefs, claim + numeric evidence. White background, ink-black text, one electric-blue accent (numbers, keywords, rules), bold two-line sans titles, monospace kickers, dark cover and decision ask, no corners (approved in template review, reference deck 025 campaign-strategy-deck).",
    "강연·키노트·브랜드·이벤트 제안. 어두운 바탕, 금색 강조 하나, 명조 제목. 한 장 한 문장·전면 사진·큰 숫자가 주인공(템플릿 검토 승인 gs-tpl-keynote).": "Talks · keynotes · brand · event proposals. Dark background, one gold accent, serif titles. One sentence per slide, full-bleed photos and big numbers take the stage (approved in template review gs-tpl-keynote).",
    "lecture 와 같은 색·글꼴·배치에서 빌드할 때 글자를 역할별 최소 크기로 일괄 확대한다(본문 15px · 각주 11px · 경로·쪽번호 12px). 상자 크기는 그대로라 촘촘한 도식(시퀀스 등)은 넘칠 수 있다 — 검사 탭으로 확인할 것.": "Same colors, fonts and layout as lecture, but text is scaled up to per-role minimum sizes at build time (body 15px · footnotes 11px · path/page number 12px). Box sizes stay the same, so dense diagrams (sequences etc.) may overflow — check with the Check tab.",
    "강의·교재용 16:9 레이아웃 21종(기존 디자인 그대로). 글자 크기는 레이아웃에 정한 값을 쓰고, 레이아웃 검사는 본문 11pt · 각주 8pt · 경로·쪽번호 9pt 기준으로 알린다 — 크기 조정은 장 단위 검토에서 슬라이드별로 한다.": "21 16:9 layouts for lectures and course books (existing design as is). Text sizes come from each layout, and the layout check warns against body 11pt · footnotes 8pt · path/page number 9pt — adjust sizes slide by slide in chapter reviews.",
    "IR·재무·이사회·공공 보고. 크림 바탕, 남색 면과 글자, 금색 보조, 명조 제목, 모서리 없음 — 원장풍 가는 선 표(템플릿 검토 추천 gs-tpl-ledger).": "IR · finance · board · public reporting. Cream background, navy panels and text, gold secondary, serif titles, no corners — ledger-style thin-rule tables (recommended in template review gs-tpl-ledger).",
    "사내 공지·환영·온보딩용 캐주얼 톤. 오렌지 강조 + 틸·바이올렛·그린 보조, 둥근 모서리를 크게. 카드·사진·큰 숫자 중심.": "Casual tone for internal notices, welcomes and onboarding. Orange accent + teal · violet · green secondaries, large rounded corners. Cards, photos and big numbers first.",
    "발주자용 RFP 요약·응답자용 제안용 격식 톤. 인디고 기본 + 골드 보조, 표·준수 매트릭스·평가 기준이 주인공.": "Formal tone for client RFP summaries and bidder proposals. Indigo base + gold secondary; tables, compliance matrices and evaluation criteria take the stage.",
    "업무 보고 - 신뢰 네이비": "Status report - trusted navy",
    "주간·월간 진행 보고용. 네이비 한 색 + 상태색(신호등)으로 절제하고, 표·KPI 숫자가 주인공. 바탕은 차가운 회색 면.": "Weekly and monthly progress reports. Restrained with one navy + status colors (traffic lights); tables and KPI numbers take the stage. Cool gray background panels.",
    "간트·마일스톤·로드맵·시간표용. 단계마다 색이 갈리도록 블루·틸·바이올렛을 단계 색으로, 바탕은 옅은 회청색.": "Gantt charts, milestones, roadmaps and timetables. Blue · teal · violet as phase colors so each phase stands apart, on a pale blue-gray background.",
    "안전 교육·현장 교육·초중등 수업·모집 포스터. 흰 바탕, 노랑 강조와 검정 띠, 빨강 경고, 굵은 고딕, 모서리 없음 — 큰 숫자·단계 띠가 주인공(템플릿 검토 추천 gs-tpl-signal).": "Safety and field training · school classes · recruiting posters. White background, yellow accent with black bands, red warnings, bold sans-serif, no corners — big numbers and step bands take the stage (recommended in template review gs-tpl-signal).",
    "이야기·회고 - 따뜻한 미색": "Story · retrospective - warm ivory",
    "프로젝트 회고·고객 사례·연말 회고용. 미색 바탕, 테라코타 강조, 명조 제목(Noto Serif KR). 한 문장·인용·큰 숫자가 주인공.": "Project retrospectives, customer cases and year-end reviews. Ivory background, terracotta accent, serif titles (Noto Serif KR). One sentence, quotes and big numbers take the stage.",
    "데이터 보고·평가·주간/월간 보고·이공계 교안. 흰 바탕, 먹색 글자, 빨강 강조 하나, 모서리 없음(템플릿 검토 승인 gs-tpl-swiss — 이전 report 대체).": "Data reports · evaluations · weekly/monthly reports · STEM course material. White background, ink-black text, one red accent, no corners (approved in template review gs-tpl-swiss — replaces the former report).",
    "결정권자가 한 번에 판단 — 요약·숫자·리스크·결정 요청·부록. 기본 구성: 표지 — 제목형 → 요약 — 결론 먼저 → KPI 대시보드 → 막대 비교 → 선택지 비교(추천 강조) → 범위·민감도 → 리스크·이슈와 요청 → 결정 요청 → 다음 행동·부탁 → 예상 질문(부록) → 끝": "Lets decision makers judge in one pass — summary · numbers · risks · decision request · appendix. Default outline: Cover — title → Summary — conclusion first → KPI dashboard → Bar comparison → Option comparison (recommendation highlighted) → Range · sensitivity → Risks · issues and asks → Decision request → Next actions · asks → Anticipated questions (appendix) → End",
    "목표→사건→선택→결과를 잡지처럼 — 인용·증거·전후 숫자. 기본 구성: 표지 — 사진 전면 → 핵심 한 문장 → 인물·대상 소개(사진+글) → 인용 — 고객·현장의 말 → 마일스톤 → 사진 도판 → 전후 비교 → 숫자 + 근거 차트 → 큰 번호 단계·요점 → 어두운 전환 문장 → 정리 → 끝": "Goal → event → choice → result, magazine style — quotes · evidence · before/after numbers. Default outline: Cover — full-bleed photo → Key sentence → People · subject intro (photo + text) → Quote — voice of the customer/field → Milestones → Photo plate → Before/after → Numbers + evidence chart → Big numbered steps · points → Dark transition sentence → Wrap-up → End",
    "목표→훅→시범→함께→혼자→나가기, 발표는 질문→방법→결과. 기본 구성: 표지 — 제목형 → 질문으로 열기 → 진행 순서 → 개념 설명 → 구조도 → 단계별 풀이 → 확인 문제 → 사진 도판 → 장단점·대비 카드 → 정리 → 예상 질문(부록) → 끝": "Goal → hook → demo → together → alone → exit; presentations go question → method → result. Default outline: Cover — title → Open with a question → Agenda → Concept explanation → Structure diagram → Step-by-step solution → Check question → Photo plate → Pros/cons · contrast cards → Wrap-up → Anticipated questions (appendix) → End",
    "가설·이슈 트리·진단·권고 — 결론형 제목과 해석 패널. 기본 구성: 표지 — 제목형 → 요약 — 결론 먼저 → 진행 순서 → [진단] → 이슈·지표 트리 → 근거 + 해석 패널 → 히트맵·코호트 → 숫자 + 근거 차트 → [제언] → 사분면 우선순위 → 선택지 비교(추천 강조) → 장단점·대비 카드 → 로드맵 Now·Next·Later → 리스크·이슈와 요청 → 결정 요청 → 끝": "Hypotheses · issue trees · diagnosis · recommendations — conclusion-style titles and interpretation panels. Default outline: Cover — title → Summary — conclusion first → Agenda → [Diagnosis] → Issue · metric tree → Evidence + interpretation panel → Heatmap · cohort → Numbers + evidence chart → [Recommendations] → Quadrant priorities → Option comparison (recommendation highlighted) → Pros/cons · contrast cards → Roadmap Now · Next · Later → Risks · issues and asks → Decision request → End",
    "결정 요청 1~2장": "Decision request in 1–2 slides",
    "1장: 결론 배너·근거 3열·결정 띠(무엇을·누가·언제까지·안 하면). 2장: 대안 비교 표.": "Slide 1: conclusion banner · three evidence columns · decision strip (what · who · by when · if not). Slide 2: alternatives comparison table.",
    "문제→해결→시장→트랙션→팀→요청, 숫자 하나가 장마다. 기본 구성: 표지 — 제목형 → 질문으로 열기 → 숫자 하나 → 핵심 한 문장 → 전후 비교 → 깔때기·시장 규모 → 숫자 + 근거 차트 → 단계 흐름 → 팀·인물 카드 → 가격·패키지 → 로드맵 Now·Next·Later → 결정 요청 → 끝": "Problem → solution → market → traction → team → ask, one number per slide. Default outline: Cover — title → Open with a question → One number → Key sentence → Before/after → Funnel · market size → Numbers + evidence chart → Step flow → Team · people cards → Pricing · packages → Roadmap Now · Next · Later → Decision request → End",
    "실적·전망·밸류에이션을 원장풍으로 — 표·범위·요약 패널. 기본 구성: 표지 — 제목형 → 요약 — 결론 먼저 → KPI 대시보드 → 추이 — 선 그래프 → 표 → 구성비 → 구성비 — 도넛 → 범위·민감도 → 근거 + 해석 패널 → 리스크·이슈와 요청 → 예상 질문(부록) → 끝": "Results · outlook · valuation in ledger style — tables · ranges · summary panels. Default outline: Cover — title → Summary — conclusion first → KPI dashboard → Trend — line chart → Table → Composition → Composition — donut → Range · sensitivity → Evidence + interpretation panel → Risks · issues and asks → Anticipated questions (appendix) → End",
    "장·절·소분류·실습 번호 체계, 공통 표지·전체 목차·개정 이력·EoD, 필수/심화, 각주(근거)·노트(원문) 규약을 갖춘 강의 교안 뼈대. 내용은 자리 표시와 일반 예제(주문 관리)다.": "A lecture course skeleton with chapter · section · sub-topic · lab numbering, shared cover · full TOC · revision history · EoD, required/advanced, and footnote (evidence) · notes (source) conventions. Content is placeholders and a generic example (order management).",
    "직관→개념→풀이→한계→흔한 실수→과제. 기본 구성: 표지 — 제목형 → 진행 순서 → 질문으로 열기 → [개념] → 개념 설명 → 구조도 → 단계별 풀이 → [적용] → 코드 설명 → 실습 → 확인 문제 → 정리 → 참고문헌·출처 → 끝": "Intuition → concept → worked solution → limits → common mistakes → assignment. Default outline: Cover — title → Agenda → Open with a question → [Concepts] → Concept explanation → Structure diagram → Step-by-step solution → [Application] → Code walkthrough → Lab → Check question → Wrap-up → References · sources → End",
    "인사이트→전략→실행→성과, 사진·브랜드 톤. 기본 구성: 표지 — 사진 전면 → 핵심 한 문장 → 인용 — 고객·현장의 말 → 깔때기·시장 규모 → 사분면 우선순위 → 구성비 — 도넛 → 사진 도판 → 로드맵 Now·Next·Later → 간트 → KPI 대시보드 → 다음 행동·부탁 → 끝": "Insight → strategy → execution → results, with photos and brand tone. Default outline: Cover — full-bleed photo → Key sentence → Quote — voice of the customer/field → Funnel · market size → Quadrant priorities → Composition — donut → Photo plate → Roadmap Now · Next · Later → Gantt → KPI dashboard → Next actions · asks → End",
    "월간 운영 보고 (11장)": "Monthly operations report (11 slides)",
    "순서 → 결론 KPI → 추이 차트 → 목표 대비 → 잘된 것·미달 → 리스크 → 원인 워터폴 → 로드맵 → 결정 요청.": "Agenda → headline KPIs → trend chart → vs. target → what went well · shortfalls → risks → cause waterfall → roadmap → decision request.",
    "인사 → 숫자로 보는 팀 → 첫 주 할 일 3 → 일정 → 담당 표 → 일하는 방식 → 버디 한마디 → 시간표 → 부탁 3가지.": "Welcome → the team in numbers → three first-week tasks → schedule → owner table → how we work → a word from your buddy → timetable → three asks.",
    "매 회차 같은 배치 — 결론 KPI·추이·상태·이슈·다음 행동. 기본 구성: 표지 — 제목형 → 요약 — 결론 먼저 → KPI 대시보드 → 추이 — 선 그래프 → 막대 비교 → 구성비 → 상태 표(신호등) → 히트맵·코호트 → 리스크·이슈와 요청 → 마일스톤 → 다음 행동·부탁 → 끝": "Same layout every time — headline KPIs · trends · status · issues · next actions. Default outline: Cover — title → Summary — conclusion first → KPI dashboard → Trend — line chart → Bar comparison → Composition → Status table (traffic lights) → Heatmap · cohort → Risks · issues and asks → Milestones → Next actions · asks → End",
    "결론 먼저(BLUF)·대안 비교·근거·예산·요청. 기본 구성: 표지 — 제목형 → 요약 — 결론 먼저 → [현황과 근거] → 근거 + 해석 패널 → 추이 — 선 그래프 → 히트맵·코호트 → 깔때기·시장 규모 → [대안과 실행] → 선택지 비교(추천 강조) → 범위·민감도 → 간트 → 리스크·이슈와 요청 → 결정 요청 → 참고문헌·출처 → 끝": "Bottom line up front (BLUF) · alternatives · evidence · budget · ask. Default outline: Cover — title → Summary — conclusion first → [Situation and evidence] → Evidence + interpretation panel → Trend — line chart → Heatmap · cohort → Funnel · market size → [Alternatives and execution] → Option comparison (recommendation highlighted) → Range · sensitivity → Gantt → Risks · issues and asks → Decision request → References · sources → End",
    "조사·분석 결과를 논지로 전달 — 결론 먼저, 근거 패널, 참고문헌. 기본 구성: 표지 — 제목형 → 요약 — 결론 먼저 → 진행 순서 → [무엇을 봤나] → 근거 + 해석 패널 → 추이 — 선 그래프 → 히트맵·코호트 → 구성비 — 도넛 → [무엇을 뜻하나] → 사분면 우선순위 → 숫자 + 근거 차트 → 범위·민감도 → 리스크·이슈와 요청 → 정리 → 참고문헌·출처 → 끝": "Delivers research and analysis as an argument — conclusion first, evidence panels, references. Default outline: Cover — title → Summary — conclusion first → Agenda → [What we looked at] → Evidence + interpretation panel → Trend — line chart → Heatmap · cohort → Composition — donut → [What it means] → Quadrant priorities → Numbers + evidence chart → Range · sensitivity → Risks · issues and asks → Wrap-up → References · sources → End",
    "사업 한 문장 → 개요 2×2 → 기능·비기능 요구(조항 번호) → 범위 밖 → 평가 기준 → 제출 일정 → 제출물 → 제약 → 접수 방법.": "One-sentence project → 2×2 overview → functional · non-functional requirements (clause numbers) → out of scope → evaluation criteria → submission schedule → deliverables → constraints → how to submit.",
    "제안 요약(결정 요청형) → 준수 매트릭스 → 과제 → 접근 → 일정 → 팀 → 평가 기준별 강점 → 효과 → 리스크 → 범위 밖·가정 → 가격 → 약속.": "Proposal summary (decision-request style) → compliance matrix → challenges → approach → schedule → team → strengths per evaluation criterion → benefits → risks → out of scope · assumptions → price → commitments.",
    "고객 과제→해법→근거→가격·일정→약속, 평가자 채점표. 기본 구성: 표지 — 제목형 → 질문으로 열기 → 요약 — 결론 먼저 → 전후 비교 → [어떻게 푸나] → 단계 흐름 → 구조도 → 사례 제시 → 인용 — 고객·현장의 말 → 숫자 + 근거 차트 → [어떻게 시작하나] → 가격·패키지 → 간트 → 팀·인물 카드 → 결정 요청 → 끝": "Customer challenge → solution → evidence → price · schedule → commitment, with the evaluator's scorecard. Default outline: Cover — title → Open with a question → Summary — conclusion first → Before/after → [How we solve it] → Step flow → Structure diagram → Case → Quote — voice of the customer/field → Numbers + evidence chart → [How we start] → Pricing · packages → Gantt → Team · people cards → Decision request → End",
    "마일스톤 → 로드맵(Now·Next·Later) → 13주 간트 → 교육 3일 시간표 → 이번 달 일정표.": "Milestones → roadmap (Now · Next · Later) → 13-week Gantt → 3-day training timetable → this month's calendar.",
    "한 문장 축 → 큰 숫자 → 흐름 → 목소리 → 잘된 것 → 어려웠던 순간 → 바꾼 것 → 가져갈 것 → 처음 문장으로.": "One-sentence thread → big number → flow → voices → what went well → hardest moment → what we changed → what we keep → back to the first sentence.",
    "비전·전략·연간 계획을 한 흐름으로 — 목표·로드맵·투자. 기본 구성: 표지 — 사진 전면 → 핵심 한 문장 → 진행 순서 → [어디에 있나] → KPI 대시보드 → 추이 — 선 그래프 → 이슈·지표 트리 → [무엇을 고르나] → 선택지 비교(추천 강조) → 사분면 우선순위 → [어떻게 가나] → 로드맵 Now·Next·Later → 마일스톤 → 간트 → 리스크·이슈와 요청 → 다음 행동·부탁 → 끝": "Vision · strategy · annual plan in one flow — goals · roadmap · investment. Default outline: Cover — full-bleed photo → Key sentence → Agenda → [Where we are] → KPI dashboard → Trend — line chart → Issue · metric tree → [What we choose] → Option comparison (recommendation highlighted) → Quadrant priorities → [How we get there] → Roadmap Now · Next · Later → Milestones → Gantt → Risks · issues and asks → Next actions · asks → End",
    "한 장 한 문장·사진·큰 숫자의 리듬. 기본 구성: 표지 — 사진 전면 → 질문으로 열기 → 사진 + 한 문장 → 어두운 전환 문장 → 숫자 하나 → 인용 — 고객·현장의 말 → 마일스톤 → 사진 도판 → 핵심 한 문장 → 큰 번호 단계·요점 → 끝": "A rhythm of one sentence per slide · photos · big numbers. Default outline: Cover — full-bleed photo → Open with a question → Photo + one sentence → Dark transition sentence → One number → Quote — voice of the customer/field → Milestones → Photo plate → Key sentence → Big numbered steps · points → End",
    "현장 사례→규칙→실습→확인→휴대 카드. 기본 구성: 표지 — 제목형 → 진행 순서 → 사례 제시 → [알아야 할 것] → 개념 설명 → 단계 흐름 → 큰 번호 단계·요점 → 장단점·대비 카드 → [해 보기] → 실습 → 확인 문제 → 사례 판단(선택지) → 정리 → 다음 행동·부탁 → 끝": "Field case → rules → practice → check → pocket card. Default outline: Cover — title → Agenda → Case → [What to know] → Concept explanation → Step flow → Big numbered steps · points → Pros/cons · contrast cards → [Try it] → Lab → Check question → Case judgment (options) → Wrap-up → Next actions · asks → End",
    "주간 진행 보고 (8장)": "Weekly progress report (8 slides)",
    "결론 KPI → 약속 대비 채점 → 이슈·요청 → 간트 → 다음 주 약속 → 요청. 매주 복제해 숫자만 바꾸는 고정 배치.": "Headline KPIs → scoring against commitments → issues · asks → Gantt → next week's commitments → asks. A fixed layout you duplicate each week and only change the numbers.",
    // ---- 0.22.0 작업 공간 관리(정리·보관)
    "정리·보관 - 산출물·고아 첨부·세션 로그·참조 없는 그림 정리, 작업 공간 zip 보관": "Tidy · archive - clean outputs, orphan attachments, session logs and unreferenced images; archive the workspace as zip",
    "정리·보관 —": "Tidy · archive —", "정리 대상을 살피는 중…": "Scanning what can be cleaned…", "작업 공간 서버가 응답하지 않으면 카드의 [시작]으로 먼저 띄우세요.": "If the workspace server does not respond, start it first with [Start] on the card.",
    "에 옮겨 두므로 되돌릴 수 있고, [비우기]로 완전히 지웁니다.": "so they can be restored; [Empty] removes them for good.", "고른 범주 정리": "Clean selected categories", "↻ 다시 살피기": "↻ Rescan", "압축 보관": "Archive as zip",
    "작업 공간(저장소 루트 표식이 있으면 루트째)을 zip 하나로 만듭니다 - 기본은 산출물(out/)·백업(.history)·휴지통·PC 전용 설정(.env·nexa-slide.local.json)·.git 제외, 요청 첨부(out/attach)는 포함. 보관 뒤 카드의 ✕ 로 목록에서 빼고 폴더를 지우면 공간이 비워집니다.": "Packs the workspace (the whole repo root when it has a root marker) into one zip - by default without outputs (out/), backups (.history), trash, per-PC settings (.env · nexa-slide.local.json) and .git; request attachments (out/attach) are included. After archiving, remove the card with ✕ and delete the folder to free space.",
    "산출물·백업까지 전부 넣기": "Include outputs and backups too", "zip 으로 보관": "Archive as zip", "보관하는 중…": "Archiving…", "정리할 범주를 고르세요": "Pick categories to clean", "보관함:": "Archive:", "zip 으로 보관했습니다": "Archived as zip",
    "백업·휴지통을 지우면 되돌리기·되살리기를 할 수 없습니다. 계속할까요?": "Removing backups and trash disables restore and undelete. Continue?", "옮겨 둔 정리 파일을 완전히 지울까요? 되돌릴 수 없습니다.": "Permanently delete the files set aside by tidy? This cannot be undone.",
    "정리하지 못했습니다": "Could not clean", "비우지 못했습니다": "Could not empty", "보관하지 못했습니다": "Could not archive", "백업 참조": "backup ref", "되돌리기·되살리기에 쓰이므로 보통은 두세요": "used for restore and undelete - usually keep", "백업이 참조하는 그림(표시)은 기본으로 남깁니다": "images referenced by backups (marked) are kept by default",
    "산출물(다시 만들 수 있음)": "Outputs (can be regenerated)", "백업·휴지통": "Backups · trash", "참조 없는 그림": "Unreferenced images", "고아 첨부": "Orphan attachments", "세션 로그": "Session logs",
    // 엔진 개발 영역 정리(서버 요청 카드 🧹, engine_tidy.py)
    "엔진 개발 영역 정리 - 고아 첨부·worktree 첨부 사본·회귀 확인 사본·OS 임시 폴더 잔여물·오래된 로그·남은 시험용 worktree": "Tidy the engine dev area - orphan attachments, worktree attachment copies, regression copies, OS temp leftovers, old logs, leftover test worktrees",
    "OS 임시 폴더의 엔진 잔여물": "Engine leftovers in the OS temp folder",
    "엔진 영역": "Engine area", "배포 중": "Deploying", " - 로그·worktree 는 건너뜁니다.": " - logs and worktrees are skipped.",
    "worktree 첨부 사본": "Worktree attachment copies", "회귀 확인 사본·임시 파일": "Regression copies · temp files", "오래된 세션·배포 로그": "Old session · deploy logs", "남은 시험용 worktree": "Leftover test worktrees",
    "문제를 되짚을 때 쓰므로 기본으로 고르지 않습니다": "used to trace problems - not selected by default", "고른 범주를 바로 지웁니다(되돌릴 수 없음). 계속할까요?": "Delete the selected categories now (cannot be undone). Continue?",

    // ---- 0.22.1 덱 탭·덱 관리
    "새 덱 만들기 - 제목만 적으면 id 는 저절로": "New deck - just give a title; the id is generated", "새 덱 제목": "New deck title", "복제한 덱의 제목": "Title of the duplicated deck",
    "시작 덱으로": "Set as start deck", "시작 덱 해제": "Unset start deck", "시작 덱을 해제했습니다": "Start deck unset", "· 시작 덱": "· start deck",

    // ---- 0.22.3 그림 프레임 효과
    "효과": "Effect", "부드러운 가장자리": "Soft edges", "둥근 모서리": "Rounded corners", "액자(흰 테두리·그림자)": "Frame (white border · shadow)", "빛(글로우)": "Glow",
    "프레임 효과 - 원본 파일은 그대로 두고 속성으로만 적용(PPTX 도 같은 효과)": "Frame effect - the original file is untouched; applied as a property (same effect in PPTX)", "프레임 효과 - 원본은 그대로": "Frame effect - original untouched",
    "수준": "Level", "약": "Low", "중": "Mid", "강": "High",

    // ---- 튜토리얼 - 최근 추가된 기능
    "최근 추가된 기능": "Recently added", "서식 줄은 요소 종류마다 자주 쓰는 설정(글머리 종류·표 행/열·도형 종류·그림 효과·링크·그림자·회전)을 바로 보입니다. 저장은 자동입니다.": "The format bar shows the settings each element type uses most (bullet style · table rows/columns · shape type · image effects · link · shadow · rotation). Saving is automatic.",
    "모드: 글자를 바로 고치고, 서식 줄로 굵게·색·크기를 바꿉니다.": "mode: edit text in place and use the format bar for bold, color and size.",
    "\"내보내기\"로 편집 가능한 PPTX·PDF 를 만듭니다(파일 이름은 덱 제목, Windows 에 PowerPoint 가 있으면 렌더 미리보기도).": "\"Export\" makes an editable PPTX or PDF (named after the deck title; with PowerPoint on Windows you also get a render preview).",
    "은 최근 24시간·미완료 요청만 보이고, [더보기]로 편집 화면 위에 요청 기록 창(퍼지 찾기 · Aa/ab/.* 토글 ·": "shows only the last 24 hours and open requests; [More] opens the request history over the editor (fuzzy search · Aa/ab/.* toggles ·",
    "슬라이드 지정)이 뜹니다. 엔진 변경으로 넘어간 요청은 \"엔진 요청 #N\" 배지가 붙고 적용되면 자동으로 다시 열립니다.": "to pick slides). Requests handed to engine changes get an \"Engine request #N\" badge and reopen automatically once applied.",
    "은 덱 제목으로 보이고 오른쪽 클릭으로 복제·시작 덱(★)·제목 바꾸기·삭제를 합니다. ＋ 는 제목만 묻습니다(id 는 저절로).": "show deck titles; right-click to duplicate, set the start deck (★), rename or delete. ＋ asks only for a title (the id is generated).",
    "에 프레임 효과(부드러운 가장자리·둥근 모서리·원형·액자·빛)를 속성으로 걸 수 있고 원본 파일은 그대로입니다. 그림이 많은 덱은 보일 때 읽습니다.": "can take frame effects (soft edges · rounded corners · circle · frame · glow) as a property; the original file is untouched. Decks with many images load them as they come into view.",
    "작업 공간 정리·보관": "Workspace tidy · archive", ": 시작 페이지 카드의 🧹 로 산출물·고아 첨부·세션 로그·참조 없는 그림을 정리하고(되돌릴 수 있음) 작업 공간을 zip 으로 보관합니다.": ": the 🧹 on a start-page card cleans outputs, orphan attachments, session logs and unreferenced images (reversible) and archives the workspace as a zip.",
    ": 기본 메뉴(☰)에서 English 를 고르면 화면 글이 영어로 바뀝니다(슬라이드 안 글은 그대로).": ": pick English in the main menu (☰) to switch the interface (slide content stays as written).",
    "요청 탭": "Requests tab", "덱 탭": "Deck tabs", 

  });
  Object.assign(en.dict, {
    // ---- 묶음 126~128: 속성 칸 '섞임' · 슬라이드 표 메뉴 묶음(DR-P29) · 요청 상태 도구
    "섞임": "Mixed", "고르기": "Select", "칸": "Cells",  // 고르기 - 단축키 도움말(en.keys.js)에 있던 것을 여기로(도움말은 여기 dict 로 떨어진다 · 표 메뉴 묶음 이름에도 쓰임)
    // ---- i18n_scan 2026-12-09 에 남아 있던 문구(편집기 · 시작 페이지)
    "채움": "Fill", "흰색": "White", "노랑": "Yellow", "그라데이션": "Gradient",
    "두 색 그라데이션 채움 - 색을 고르면 단색으로 돌아간다": "Two-color gradient fill - picking a color returns to a solid fill",
    "행 높이": "Row height", "열 너비": "Column width", "사용자 지정": "Custom", "내용에 맞춰 나눔": "Fit to content",
    "내용에 맞춰 열을 나눈다 - 글이 짧은 열은 좁게, 남는 너비는 글이 긴 열에. 글을 고치면 다시 맞춘다(병합 칸이 있는 표는 지금 너비 그대로)": "Size columns to their content - narrow for short text, the rest goes to long text. Refits when text changes (tables with merged cells keep their widths)",
    "지금 열 너비를 그대로 둔다 - 열 경계를 끌거나 열 비율을 적으면 이쪽으로 바뀐다": "Keep the current column widths - dragging a column border or typing ratios switches to this",
    "이 서식을 새 표 요소의 기본으로": "Use this format as the default for new tables",
    "시트에서 표·차트": "Table · chart from a sheet", "슬라이드 미리보기 보이기/숨기기": "Show/hide slide thumbnails",
    "슬라이드 미리보기 접기/펴기 (Ctrl+Shift+\\)": "Collapse/expand slide thumbnails (Ctrl+Shift+\\)",
    "가려진 단추 더 보기": "More buttons", "다른 색 고르기(테마 색 · 표준 색 · 직접 고르기)": "More colors (theme · standard · custom)",
    "모아 두기": "Queue", "바로 보내기": "Send now",
    "모아 두기 (Enter) - 보내지 않고 적어 둔다. 여러 개를 모아 한꺼번에 보내면 한 번에 처리됩니다": "Queue (Enter) - note it without sending. Send several together and they are handled in one go",
    "바로 보내기 (Ctrl+Enter) - 이 요청 하나를 지금 세션에 전달": "Send now (Ctrl+Enter) - pass this one request to the session right away",
    "글자·모양": "Text · appearance", "끌어서 회전(Shift = 15° 단위)": "Drag to rotate (Shift = 15° steps)", "시계 방향, 가운데 기준": "Clockwise, around the center", "회전 · 뒤집기": "Rotate · flip", "뒤집을 수 있는 개체(도형 · 글 상자 · 그림 - 잠기지 않은 것)를 고른 뒤 쓸 수 있습니다": "Select an object that can be flipped (shape · text box · image - not locked) first",
    "새 덱 만들기 - 유형(슬라이드·시트·페이지)을 고른다": "New deck - choose a type (slides · sheet · page)",
    "덱 - 누르면 바뀐다 · 끌거나 휠로 좌우 이동 · 오른쪽 클릭: 제목·복제·시작 덱·삭제": "Decks - click to switch · drag or wheel to scroll · right-click: title · duplicate · start deck · delete",
    "서버가 AI(claude·codex)를 띄워 화면에서 보낸 요청을 처리합니다. 터미널 세션(Monitor)과 함께 쓸 수 없습니다.": "The server starts an AI (claude · codex) to handle requests sent from the editor. It cannot be used together with a terminal session (Monitor).",
    "추천 - 새로 둘러보기": "Recommended - explore something new",
    "또는 PPT 파일로 시작": "Or start from a PPT file", "PPT 파일 고르기…": "Choose a PPT file…", "(고르지 않음 - 시작용 내용으로 만든다)": "(none - create with starter content)",
    "시트 테마": "Sheet theme", "기본 산출물": "Standard deliverable", "이 테마로 새 시트": "New sheet with this theme", "화면 설계서": "Screen design spec", "슬라이드 덱": "Slide deck",
    "기존 시작용 내용": "Existing starter content", "기존 템플릿": "Existing templates", "시각 템플릿": "Visual template", "참고 덱": "Reference deck", "슬라이드 유형": "Slide types",
  });
  // ---- 댓글(스레드 - 공용 nexa-comments.js · 세 화면 같은 문구. 요청 메모 · 시트 메모(노트)와 다른 것)
  Object.assign(en.dict, {
    "댓글": "Comments", "새 댓글": "New comment", "＋ 새 댓글": "+ New comment", "답글": "Reply", "✓ 해결": "✓ Resolve", "해결됨": "Resolved",
    "해결된 댓글 보기": "Show resolved", "화면 표지": "Markers", "이름 정하기": "Set name", "고치기": "Edit", "댓글 달기": "Post", "위치 없음": "No location",
    "댓글이 없습니다": "No comments", "해결되지 않은 댓글이 없습니다": "No open comments",
    "고른 곳에 ＋ 새 댓글 (Ctrl+Alt+M · 오른쪽 클릭 메뉴)": "Add one where you selected with + New comment (Ctrl+Alt+M · right-click menu)",
    "댓글 (Ctrl+Enter = 달기 · Esc = 취소)": "Comment (Ctrl+Enter = post · Esc = cancel)", "답글 (Ctrl+Enter = 달기)": "Reply (Ctrl+Enter = post)",
    "내 글 고치기": "Edit my comment", "이 답글 지우기": "Delete this reply", "이 댓글과 답글 지우기": "Delete this comment and its replies", "그곳으로": "Go there",
    "달린 곳이 사라졌습니다 - 필요 없으면 지우세요": "What it was attached to is gone - delete it if no longer needed", "다시 열어 목록에 보이게": "Reopen and show in the list",
    "해결 - 목록에서 숨긴다(해결된 댓글 보기로 다시 본다)": "Resolve - hides it from the list (see it again with Show resolved)",
    "고른 요소나 자리에 댓글 (Ctrl+Alt+M)": "Comment on the selected element or spot (Ctrl+Alt+M)", "해결한 댓글도 목록 · 화면에 보인다": "Also show resolved comments in the list and on the canvas",
    "댓글이 달린 곳에 말풍선 표지를 보인다(발표 · 인쇄 · 내보내기에는 나오지 않는다)": "Show a balloon marker where comments are attached (not shown in presentations, printing or exports)",
    "댓글에 보일 내 이름 바꾸기": "Change the name shown on my comments",
    "달린 요소 · 글 · 셀이 지워져 자리를 알 수 없는 댓글 - 읽고 지울 수 있다": "Comments whose element, text or cell was deleted - you can read and delete them",
    "댓글을 달 곳을 고르세요": "Select where to comment",
    "댓글에 보일 이름 - 처음 한 번만 묻습니다(댓글 패널의 이름 단추로 바꿀 수 있습니다)": "Name to show on comments - asked only once (change it with the name button in the Comments panel)",
    "댓글에 보일 이름": "Name to show on comments", "이 답글을 지울까요?": "Delete this reply?", "이 댓글을 지울까요?": "Delete this comment?", "슬라이드 위 자리": "Spot on the slide", "다른 곳으로 옮겨 쓰던 새 댓글을 닫았습니다": "Moved elsewhere - closed the new comment you were writing",
    "댓글 - 사람끼리 남기는 글 스레드(Word 댓글로 내보낸다 · Ctrl+Alt+M)": "Comments - discussion threads between people (exported as Word comments · Ctrl+Alt+M)", "문단": "Paragraph",
    "댓글 - 사람끼리 남기는 글 스레드(PowerPoint 댓글로 내보낸다 · Ctrl+Alt+M)": "Comments - discussion threads between people (exported as PowerPoint comments · Ctrl+Alt+M)",
  });
  en.patterns.push(
    [/^이 댓글과 답글 (\d+)개를 지울까요\?$/, "Delete this comment and its $1 repl(ies)?"], [/^허브 로그인 이름\((.+)\)으로 답니다$/, "Commenting as your hub login name ($1)"],
  );
  // ---- 시트 댓글(셀 키 cm - sheetcmt.js · 메모(노트)와 한 칸에 함께 두지 않는다)
  Object.assign(en.dict, {
    "이 칸에는 댓글이 있습니다 - 메모와 댓글은 한 칸에 함께 둘 수 없습니다(댓글 탭에서 답글을 다세요)": "This cell has a comment - a cell cannot have both a note and a comment (reply in the Comments tab)",
    "이 칸에는 댓글이 있습니다 - 메모와 댓글은 한 칸에 함께 둘 수 없습니다(댓글 탭)": "This cell has a comment - a cell cannot have both a note and a comment (Comments tab)",
    "이 칸의 메모를 댓글로 바꿉니다 - 메모 글이 댓글의 첫 글이 되고 메모는 없어집니다(한 칸에 메모와 댓글을 함께 둘 수 없습니다)": "Convert this cell's note to a comment - the note text becomes the first post and the note is removed (a cell cannot have both)",
    "댓글로 바꾸기": "Convert to comment",
    "댓글 - 사람끼리 남기는 글 스레드(Excel 댓글로 내보낸다 · Ctrl+Alt+M)": "Comments - discussion threads between people (exported as Excel comments · Ctrl+Alt+M)",
  });
  en.patterns.push([/^댓글 · (.+)$/s, "Comment · $1", "whole"]);
  // ---- 시트 차트(sheetchart.js - 탭 drawings type chart) 알림
  Object.assign(en.dict, {
    "차트로 그릴 데이터가 없습니다 - 표(첫 행 = 계열 이름 · 첫 열 = 범주)를 고르고 넣으세요": "No data to chart - select a table (first row = series names · first column = categories) and insert again",
    "범위를 적으세요(예: A1:D6 · '탭'!A1:D6)": "Enter a range (e.g. A1:D6 · 'Tab'!A1:D6)",
  });
  // ---- 시트 행 · 열 삽입/삭제(sheet.js insDel · protDeny · sizeDialog) 알림
  Object.assign(en.dict, {
    "보호된 시트에서는 할 수 없습니다 - 탭 오른쪽 메뉴 '시트 보호 해제' 뒤에 하세요": "Not allowed on a protected sheet - use 'Unprotect sheet' in the tab menu first",
    "시트 전체를 고른 채로는 삽입할 수 없습니다 - 행이나 열을 고르세요": "Cannot insert with the whole sheet selected - select rows or columns",
    "시트 전체를 고른 채로는 삭제할 수 없습니다 - 행이나 열을 고르세요": "Cannot delete with the whole sheet selected - select rows or columns",
    "행 높이는 16~800 사이의 숫자(px)로 적으세요": "Enter a row height between 16 and 800 (px)",
    "열 너비는 24~2000 사이의 숫자(px)로 적으세요": "Enter a column width between 24 and 2000 (px)",
  });
  en.patterns.push([/^(.+)에 걸쳐 있어 셀을 (밀|당길) 수 없습니다 - 엑셀과 같이 막았습니다\(행 · 열 전체로 하거나 범위를 바꾸세요\)$/, (m, a, b) => `Cannot ${b === "밀" ? "shift" : "pull"} cells across ${a.replace(/^병합 칸/, "a merged cell").replace(/^표/, "a table").replace(/^조건부 서식/, "conditional formatting").replace(/^필터/, "a filter")} - blocked like Excel (use entire rows · columns or change the range)`, "whole"]);  // 셀 단위 삽입 · 삭제(sheet.js shiftCells)
  en.patterns.push([/^내보냈습니다: (.+) - CP949 로 쓸 수 없는 글자 (\d+)개는 \? 로 바꿨습니다\(UTF-8 로 내보내면 그대로\)$/, "Exported: $1 - $2 character(s) not in CP949 were replaced with ? (export as UTF-8 to keep them)", "whole"]);  // CSV CP949 내보내기(sheet.js exportCsv)
  en.patterns.push([/^(\S+) 로 차트를 넣었습니다 - 값을 고치면 차트도 다시 그려집니다\(속성 패널에서 종류 · 제목 · 범위\)$/, "Inserted a chart from $1 - it redraws when the values change (type · title · range in the Properties panel)", "whole"]);
  en.patterns.push([/^지금 계산 - 모든 탭을 다시 계산했습니다\(바뀐 칸 (\d+)개\)$/, "Calculate Now - recalculated all tabs ($1 cell(s) changed)"], [/^시트 계산 - 이 탭을 다시 계산했습니다\(바뀐 칸 (\d+)개\)$/, "Calculate Sheet - recalculated this tab ($1 cell(s) changed)"]);
  en.patterns.push(
    [/^확인하지 않은 변경 (\d+)개$/, "$1 unreviewed change(s)"], [/^전체 (\d+)개$/, "All $1"], [/^더 보기 \(전체 (\d+)개\)$/, "More (all $1)"],
    [/^추천 - (.+) 와 비슷한 색 \(점수 ([\d.]+)\)$/, "Recommended - colors similar to $1 (score $2)"],
    [/^(.+) \((페이지|시트)\) · id (\S+) - 오른쪽 클릭: 제목·복제·시작 덱·삭제$/, (m, a, b, c) => `${a} (${b === "페이지" ? "page" : "sheet"}) · id ${c} - right-click: title · duplicate · start deck · delete`],
    [/^그 뒤 다른 창·AI 가 고친 (\d+)곳은 되돌리지 않았습니다\(밖의 변경은 변경 탭에서 되돌립니다\)$/, "Kept $1 later change(s) made in another window or by AI (undo those from the Changes tab)"],
    [/^굵게 \(Ctrl\+B\) - 섞임\(누르면 모두 굵게\)$/, "Bold (Ctrl+B) - mixed (click to make all bold)"],
  );
  en.patterns.push(
    [/^(\S+) · (\S+) 바탕 · 만들 때 함께$/, "$1 · based on $2 · created with the workspace"],  // 0.22.26 새로 만들기 ①의 회사 템플릿 카드
    [/^칸을 (\d+)열 × (\d+)행으로 나눴습니다 \(Ctrl\+Z 로 되돌리기\)$/, "Split the cell into $1 columns × $2 rows (Ctrl+Z to undo)"],  // PG-134 ④
    [/^머리 행을 나누려고 표 객체로 바꾸고 칸을 (\d+)열 × (\d+)행으로 나눴습니다\(서식·글은 그대로 · Ctrl\+Z 로 되돌리기\)$/, "Converted to a table object to split the header row, and split the cell into $1 columns × $2 rows (formatting and text kept · Ctrl+Z to undo)"],  // PG-134 ④
    [/^행 (\d+)개 삭제$/, "Delete $1 rows"], [/^열 (\d+)개 삭제$/, "Delete $1 columns"], [/^셀 \((.+)행, (.+)열\)$/, "Cell (row $1, col $2)"],
    [/^(열|행)을 (\d+) → (\d+) 로 옮겼습니다 \(Ctrl\+Z 로 되돌리기\)$/, (m, a, b, c) => `Moved ${a === "열" ? "column" : "row"} ${b} → ${c} (Ctrl+Z to undo)`],
    [/^열 (\d+) 선택 \(Shift 범위 · Ctrl 더하기\) · 고른 열의 띠를 끌면 옮기기$/, "Select column $1 (Shift range · Ctrl add) · drag a selected column's strip to move it"],
    [/^행 (\d+) 선택 \(Shift 범위 · Ctrl 더하기\) · 고른 행의 띠를 끌면 옮기기$/, "Select row $1 (Shift range · Ctrl add) · drag a selected row's strip to move it"],
    [/^엔진 요청 #(\d+)$/, "Engine request #$1"], [/^엔진 요청 #(\d+) 처리됨(\(커밋 [^)]*\))? - 운영 서버에 적용\(재시작\)되면 다시 처리합니다\.$/, "Engine request #$1 done$2 - handled again once applied to the server (restart)."],
    [/^엔진 요청 #(\d+) 적용됨(\(main [^)]*\))? - 다시 처리합니다\.$/, "Engine request #$1 applied$2 - handling again."], [/^엔진 요청 #(\d+) 거절됨(.*)$/, "Engine request #$1 rejected$2"],
    [/^(.+) \((\d+)장\) · id (\S+)( · 시작 덱)? - 오른쪽 클릭: 제목·복제·시작 덱·삭제$/, (m, a, b, c, d) => `${a} (${b} slides) · id ${c}${d ? " · start deck" : ""} - right-click: title · duplicate · start deck · delete`],
    [/^(.+) · id (\S+)$/, "$1 · id $2"], [/^만들었습니다: (.*)$/, "Created: $1"], [/^복제했습니다: (.*)$/, "Duplicated: $1"], [/^시작 덱: (.*)$/, "Start deck: $1"], [/^휴지통으로 옮겼습니다: (.*)$/, "Moved to trash: $1"],
    [/^덱 "(.+)" 을 지울까요\? (.*)$/, "Delete deck \"$1\"? It moves to decks/.trash/ together with its requests, history, attachments and content."],
    [/^(.+) \(방금\)$/, "$1 (just now)"],
    [/^· 정리 대상 (\d+)개 · (.+)\. 지운 파일은$/, "· $1 items to clean · $2. Removed files are moved to"], [/^(\d+)개 · (.+)$/, "$1 · $2"], [/^비우기 \((\d+)건 · (.+)\)$/, "Empty ($1 · $2)"],
    [/^정리: (\d+)개 · (.+) → (.+)$/, "Cleaned: $1 · $2 → $3"], [/^비움 (.+)$/, "Emptied $1"], [/^정리: (\d+)개 · (.+) 지움$/, "Cleaned: deleted $1 · $2"],
    [/^· 정리 대상 (\d+)개 · (.+)\. 다시 생기거나 기록뿐인 파일이라 옮겨 두지 않고 바로 지웁니다\. 큐·배포 기록·처리 중 요청의 첨부·최근 로그는 남깁니다\.$/, "· $1 items to clean · $2. These are regenerable or log-only files, so they are deleted right away (not set aside). The queue, deploy record, attachments of active requests and recent logs are kept."],
    // ---- 0.21.41 - 변수 든 문구
    [/^(.+): 설치됨$/, "$1: installed"], [/^로그인됨 (.+)$/, "signed in $1"], [/^(.+): 미설치 \(미확인\)$/, "$1: not installed (unverified)"], [/^(.+): 미설치$/, "$1: not installed"],
    [/^(.*)<제목>$/, "$1<Title>"], [/^([\s\S]+)\n이미지: (.*)$/, (m, a, b) => `${t(a)}\nImage: ${b.split(" · ").map((x) => t(x)).join(" · ")}`],
    [/^만들 위치: (.*) \(작업 공간 (.*)\)$/, "Location: $1 (workspace $2)"], [/^(\d+)장$/, "$1 slides"], [/^(\d+)분$/, "$1 min"],
    [/^설치됨 · 로그인됨 (.+)$/, "installed · signed in $1"], [/^설치됨 · 로그인 안 됨$/, "installed · not signed in"],
    [/^한도: 유휴 (\d+)분 · 턴 (\d+)분 · 동시 (\d+)\. 서버가 꺼져 있으면 먼저 띄웁니다\.$/, "Limits: idle $1 min · turn $2 min · concurrent $3. Starts the server first if it is off."],
    [/^\(기본 (.+) — 기본\)$/, "(default $1 — default)"], [/^\(기본 (.+) — 작업 공간\)$/, "(default $1 — workspace)"], [/^\(기본 (.+) — (.+)\)$/, "(default $1 — $2)"],
    [/^템플릿: (.*)$/, (m, a) => "Template: " + t(a)], [/^처리 대기 (\d+)건 · 엔진 세션 꺼짐$/, "$1 waiting · engine session off"],
    [/^(\d+)장 수정$/, "$1 slides edited"], [/^(\d+)장 추가$/, "$1 slides added"], [/^(\d+)장 삭제$/, "$1 slides removed"], [/^저장 (\d+)회(\(요약\))?$/, (m, a, b) => `saved ${a}×${b ? " (summary)" : ""}`],
    [/^만듦 (.*)$/, "created $1"], [/^갱신 (.*)$/, "updated $1"], [/^다른 편집기\((\w+)\)에서 수정 - 협업$/, "Edited in another editor ($1) - collaboration"],
    [/^(.+) \((\d+)(분|시간|일) 전\)$/, (m, a, b, c) => `${a} (${b} ${({ "분": "min", "시간": "h", "일": "d" })[c]} ago)`],
    [/^작업 공간 서버로 바로 열기\(새 탭\) - (.*)$/, "Open the workspace server directly (new tab) - $1"], [/^작업 공간 ([A-Za-z]:\\.*|\/.*)$/, "Workspace $1"],
    [/^최근 \((\d+)\)$/, "Recent ($1)"], [/^전체 (\d+)건$/, "All $1"], [/^더보기 · 이전 (\d+)$/, "More · $1 older"], [/^(\d+) \/ (\d+)건$/, "$1 / $2"],
    [/^글머리 종류 - 항목 (.+) · 하위 (.+) \(글 앞에 직접 적은 번호·기호가 우선\)$/, "Bullet style - item $1 · sub $2 (a number or symbol typed at the start takes precedence)"],
    [/^회전 (-?[\d.]+)°$/, "Rotate $1°"], [/^회전 \(지금 (\d+)°\) - 시계 방향, 중심 기준$/, "Rotate (now $1°) - clockwise, around the center"], [/^회전·뒤집기 - 지금 (\d+)°(.*)$/, (m, a, b) => `Rotate · flip - now ${a}°${b.replace("· 좌우", "· horizontal").replace("· 상하", "· vertical")}`],
    [/^링크 - (.+) \(발표 화면에서 누르면 이동 · PPTX 도 같음\)$/, (m, a) => `Link - ${a === "없음" ? "none" : a} (click in the presentation to go there · same in PPTX)`],
    [/^(채우기|테두리|머리 행 면|머리 행 글자색|점 색\(기호 글머리\)|글자색|아이콘 색|대비 색\(안쪽 무늬\)) - (.+)$/, (m, a, b) => `${t(a)} - ${b === "없음" ? "none" : b === "기본" ? "default" : b}`],
    [/^이 슬라이드만 - (.+)$/, "This slide only - $1"], [/^묶음 풀기 \(Ctrl\+Shift\+G\) - 자식 (\d+)개를 낱개로$/, "Ungroup (Ctrl+Shift+G) - $1 children to separate elements"],
    [/^문단 (앞|뒤) 간격 px \(지금 (.+)\)$/, (m, a, b) => `Space ${a === "앞" ? "before" : "after"} px (now ${b})`],
    [/^줄 (높이|간격) \(지금 (.+)\)$/, (m, a, b) => `Line ${a === "높이" ? "height" : "spacing"} (now ${b})`], [/^항목 간격 px \(지금 (.+)\)$/, "Item gap px (now $1)"], [/^하위 크기 px \(지금 (.+)\)$/, (m, a) => `Sub size px (now ${a.replace("자동", "auto")})`],
    [/^(\d+) \((-\d+)\)$/, "$1 ($2)"], [/^코드 언어 - (.+)$/, "Code language - $1"],
    // 슬라이드 요청 탭 입력 칸(studio.js - Enter = 모아 두기 · Ctrl+Enter = 바로 보내기 · Shift+Enter = 줄바꿈)
    [/^슬라이드 (\d+) 전체에 대한 요청 - 예: (.*) \(Enter = 모아 두기$/, "Request for all of slide $1 - e.g. split this table into two slides (Enter = queue"],  // 글에 ' · ' 가 있어 i18n.js 가 조각마다 번역한다 - 첫 조각(일반 '슬라이드 N…' 패턴보다 앞) · 나머지 두 조각
    [/^Ctrl\+Enter = 바로 보내기$/, "Ctrl+Enter = send now"], [/^Shift\+Enter = 줄바꿈\)$/, "Shift+Enter = newline)"],
    [/^슬라이드 (\d+) 전체에 대한 요청 - 예: (.*) \(Enter = 남기기, Shift\+Enter = 줄바꿈\)$/, "Request for all of slide $1 - e.g. split this table into two slides (Enter = save, Shift+Enter = newline)"],
    [/^이 슬라이드 \((\d+)\)$/, "This slide ($1)"], [/^전체 \((\d+)\)$/, "All ($1)"], [/^(\d+)자$/, "$1 chars"], [/^· (\d+)자$/, "· $1 chars"], [/^레이아웃 (\S+)$/, "layout $1"], [/^템플릿 (\S+)$/, "template $1"], [/^최소 (.+)$/, "min $1"], [/^덱 전체 (.*)$/, "Whole deck $1"],
    [/^\(작업 공간 - (.+)\)$/, "(workspace - $1)"], [/^\(덱 (\d+)개\)$/, "($1 decks)"], [/^요소 \((\d+)\) - 가려진 요소도 여기서 선택$/, "Elements ($1) - hidden elements can be selected here too"],
    [/^오늘 (\d\d:\d\d)$/, "today $1"], [/^만들 위치: (.*)$/, "Location: $1"], [/^복사 위치: (.*)$/, "Copy location: $1"], [/^(.+) · lecture 바탕$/, "$1 · based on lecture"], [/^(.+) · 템플릿 (\S+)$/, "$1 · template $2"],
    [/^슬라이드 (\d+)(.*)$/, "Slide $1$2"], [/^포트 (\d+)(.*)$/, "Port $1$2"], [/^덱 (\d+)$/, "$1 decks"], [/^요청 (\d+)개 보내기$/, "Send $1 requests"], [/^초안 (\d+)개 보내기$/, "Send $1 drafts"],
    [/^요청 (\d+)$/, "Requests $1"], [/^대기 (\d+)$/, "waiting $1"], [/^처리 중 (\d+)$/, "working $1"], [/^대기 요청 (\d+)$/, "$1 waiting"], [/^턴 (\d+)$/, "turn $1"], [/^턴 (\d+) 시작(.*)$/, "Turn $1 started$2"], [/^턴 (\d+) 끝(.*)$/, "Turn $1 ended$2"],
    [/^세션 처리 중 (\d+)$/, "Session working $1"], [/^요청 처리 중 (\d+)$/, "Working on $1 requests"], [/^웹 세션 처리 중 \(턴 (\d+)\)$/, "Web session working (turn $1)"], [/^웹 세션 처리 중\(턴 (\d+)\)$/, "Web session working (turn $1)"],
    [/^전체 \((\d+)\)$/, "All ($1)"], [/^(\d+) \/ 2000$/, "$1 / 2000"], [/^(\d+)분째$/, "$1 min"], [/^(\d+)분 전$/, "$1 min ago"], [/^(\d+)시간 전$/, "$1 h ago"], [/^(\d+)일 전$/, "$1 days ago"], [/^(\d+)초 전$/, "$1 s ago"],
    [/^레이아웃 검사 - ERROR (\d+) · WARNING (\d+)$/, "Layout check - ERROR $1 · WARNING $2"], [/^시작 페이지 · 포트 (\d+)(.*)$/, "Start page · port $1$2"], [/^작업 공간 서버 · 포트 (\d+)(.*)$/, "Workspace server · port $1$2"],
    [/^시작했습니다 - (.*)$/, "Started - $1"], [/^웹 세션 시작 - (.*)$/, "Web session started - $1"], [/^엔진 개발 세션 시작 - (.*)$/, "Engine session started - $1"], [/^엔진 요청 #(\d+) 을 넣었습니다$/, "Engine request #$1 added"],
    [/^모델을 (.+) 로 바꿨습니다$/, "Model changed to $1"], [/^턴이 끝난 뒤 (.+) 로 바뀝니다$/, "Changes to $1 after this turn"], [/^마지막 · (.*)$/, "last · $1"], [/^상태 (\w+)(.*)$/, "state $1$2"], [/^유형 바꾸기 - 슬라이드 (\d+)$/, "Change type - slide $1"],
    [/^이 세션에 (git 기록|push|저장소 루트 접근) 허용$/, (m, a) => "Allow " + ({ "git 기록": "git commits", push: "push", "저장소 루트 접근": "repo root access" })[a] + " in this session"],
    [/^덱 (\S+) 을 만들었습니다\(표지 1장\)$/, "Deck $1 created (1 cover slide)"], [/^(\S+) → (\S+) 으로 바꿨습니다$/, "Renamed $1 → $2"], [/^(\S+) 을 휴지통으로 옮겼습니다\((.*)\)$/, "Moved $1 to trash ($2)"],
    [/^덱 (\S+) 을 지울까요\? (.*)$/, "Delete deck $1? It moves to decks/.trash/ together with its requests, history, attachments and content."], [/^덱 관리 실패: (.*)$/, "Deck management failed: $1"],
    [/^칸 (\d+)개를 잘라냈습니다\(칸은 남고 글만 비움\)$/, "Cut $1 cells (the cells stay, only the text is cleared)"], [/^칸 (\d+)개를 복사했습니다 - 표 전체를 복사하려면 Esc 를 누른 뒤에$/, "Copied $1 cells - press Esc first to copy the whole table"], [/^이 요소 (\d+)개에 요청 메모(\(세션에 보냄\))?$/, "Request memo on these $1 elements$2"], [/^이 요소 (\d+)개에서 무엇을 바꿀까요\?$/, "What should change in these $1 elements?"], [/^요소 (\d+)개 \((.*)\)$/, "$1 elements ($2)"], [/^(\S+) 외 (\d+)$/, "$1 +$2"],
    [/^ID (\w+) · 턴 전$/, "ID $1 · no turn yet"],
    [/^덱 세트 (\S+)$/, "deck set $1"], [/^(작업 공간|템플릿) 세트 (\S+)$/, (m, a, b) => `${a === "작업 공간" ? "workspace" : "template"} set ${b}`], [/^이 브라우저에 없음: (.*) - 대체 글꼴로 보이는 중\(PPTX 는 받는 PC 의 글꼴\)$/, "Not on this browser: $1 - shown with a fallback font (PPTX uses the recipient's fonts)"],
    [/^지금은 터미널 세션 (.+)\(pid (\d+)\)이 맡고 있다 - (.*)$/, "A terminal session $1 (pid $2) holds the queue now - end its Monitor so another session or a web session can take over."], [/^지금은 웹 엔진 세션\((.*)\)이 맡고 있어 터미널 명령은 거절된다 - (.*)$/, "A web engine session ($1) holds the queue now, so the terminal command is refused - press [Stop session] above first, then run it."],
    [/^더 보기 \(전체 (\d+)건\)$/, "More (all $1)"], [/^더 보기 \((\d+)건 더 · 남은 (\d+)건\)$/, "More ($1 more · $2 left)"], [/^(\d+) \/ (\d+)건$/, "$1 / $2"], [/^(\d+)건$/, "$1 items"],
    [/^요청(\d+)$/, "Req $1"], [/^처리(\d+)$/, "Working $1"], [/^변경(\d+)$/, "Changes $1"],
    [/^(.+) \((\d+)장\) - 오른쪽 클릭: 제목·이름 바꾸기·삭제$/, "$1 ($2 slides) - right-click: title · rename · delete"], [/^자동 \((\d+)\)$/, "auto ($1)"], [/^세트 (\S+)$/, "set $1"], [/^· 마지막 · (.*)$/, "· last · $1"], [/^세션 연결 없음 - 마지막 확인 (.*)$/, "No session - last seen $1"],
    [/^세션 ID (\w+) 복사$/, "Copy session ID $1"], [/^확인 명령을 복사했습니다 - (.*)$/, "Copied the command - $1"], [/^세션 ID 를 복사했습니다 - (.*)$/, "Copied the session ID - $1"],
    [/^승인 대기 엔진 요청 (\d+)건(.*)$/, "$1 engine requests awaiting approval$2"], [/^기본 메뉴 - 승인 대기 (\d+)건(.*)$/, "Main menu - $1 awaiting approval$2"], [/^승인 대기 (\d+)건$/, "$1 awaiting approval"],
    [/^처리 대기 (\d+)건 · 세션 꺼짐(.*)$/, "$1 waiting · session off$2"], [/^(.+) 님이 (.+) 에 시작을 요청(.*)$/, "$1 asked to start at $2$3"], [/^엔진 요청 #(\d+) 을 넣었습니다 — (.*)$/, "Engine request #$1 added — $2"],
    [/^엔진 개발 세션이 꺼져 있어 관리자가 시작해야 처리됩니다(.*)$/, "The engine session is off; an admin must start it before this is handled$1"],
    [/^세션이 꺼져 있어 대기 요청 (\d+)건이 처리되지 않습니다 - $/, "The session is off, so $1 waiting requests are not being handled - "], [/^(서버 재시작으로 세션 종료됨|유휴로 세션 종료됨|사용자가 세션 중지|오류로 세션 종료됨)\((.+)\)$/, (m, a, b) => en.dict[a] + "(" + b + ")"], [/^기록 - (.+)$/, "History - $1"], [/^변경 - (.+)$/, "Changes - $1"], [/^이 서버의 작업 공간 (.*)$/, "This server's workspace $1"], [/^작업 공간 ([A-Za-z]:\.+|\/.+)$/, "Workspace $1"], [/^(\d+)개$/, "$1"], [/^#(\d+) 를 거절할까요\?$/, "Reject #$1?"],
    [/^#(\d+) 의 커밋을 main 에 병합하고 서버를 재시작했나요\? 적용됨으로 표시합니다\.(\n병합 커밋\(main\) 해시:)?$/, (m, a, b) => `Did you merge #${a}'s commit into main and restart the server? It will be marked applied.${b ? "\nMerge commit (main) hash:" : ""}`],
  );
  // ---- 보기 전용 공유 링크 창(engine-request #2, studio.js shareDlg) - 보기 페이지·계정 카드의 글은 en.pages.js
  Object.assign(en.dict, {
    "공유 링크… (보기 전용)": "Share link… (view only)", "공유 링크는 허브(시작 페이지)를 거쳐 열었을 때만 만들 수 있습니다": "Share links can only be created when Studio was opened through the hub (start page)",
    "공유 링크 - ": "Share link - ", "로그인 없이 이 덱을 보기만 하는 주소입니다 - 발표자 노트·숨김 슬라이드는 보이지 않고, 편집·내보내기는 할 수 없습니다. 주소는 만들 때 한 번만 보이니 복사해 두세요. 받은 사람은 누구나 열 수 있으니 필요하면 비밀번호를 두세요.":
      "A URL that shows this deck read-only without login - presenter notes and hidden slides are not included, and editing or exporting is not possible. The URL is shown only once, so copy it now. Anyone who receives it can open it, so set a password if needed.",
    "새 링크 (복사해서 보내세요)": "New link (copy and send)", "열어 보기": "Open", "새 링크 만들기": "Create a link", "만료": "Expires", "1일": "1 day", "7일": "7 days", "30일": "30 days", "직접…": "Custom…",
    "비밀번호 (선택, 4자 이상)": "Password (optional, 4+ chars)", "만들기": "Create", "공유 링크 만들기는 관리자만 할 수 있습니다(전역 설정 shareCreate).": "Only admins can create share links (global setting shareCreate).",
    "만든 사람": "Created by", "만든 때": "Created", "조회": "Views", "유효": "Active", "회수됨": "Revoked", "회수": "Revoke", "아직 없습니다.": "None yet.",
    "모든 링크는 ": "All links are listed on the ", "계정 페이지 ↗": "account page ↗", " 에서 봅니다.": ".", "내가 만든 링크만 보입니다. 회수는 만든 사람 또는 관리자가 할 수 있습니다.": "Only links you created are shown. The creator or an admin can revoke a link.",
    "공유 링크를 복사했습니다": "Share link copied", "공유 링크를 만들었습니다 - 복사해서 보내세요": "Share link created - copy and send it", "이 링크를 회수할까요? 받은 사람은 더 이상 열 수 없습니다.": "Revoke this link? Recipients will no longer be able to open it.",
    "회수했습니다": "Revoked", "비밀번호는 4자 이상": "Password must be 4+ characters",
    // ---- 0.25.151 단축키 도움말 '링크' 줄(편집 화면 Ctrl+클릭 = 링크로 이동)
    "+클릭 = 링크로 이동(다른 장 · 웹 주소) · 링크가 걸린 요소를 선택에 더하려면": "+click = follow the link (another slide · web address) · to add a linked element to the selection, use",
    "+클릭": "+click",
    // ---- 페이지 단축키 도움말 '표' 줄(칸에서 행 · 열 옮기기)
    "칸에서": "In a cell:", "행 옮기기 ·": "move row ·", "열 옮기기": "move column",
    // ---- 그림 '원래 크기'(공용 NexaObjects.naturalSize - 시트 · 페이지 · 슬라이드 그림 메뉴)
    "원래 크기": "Original size", "그림 파일의 원래 픽셀 크기로": "To the image file's original pixel size",
    "그림 파일을 아직 읽지 못했습니다 - 잠시 뒤 다시 해 주세요": "The image file has not loaded yet - try again in a moment", "이미 원래 크기입니다": "Already at original size",
    // ---- 시트 그림 속성 - 원본 크기 · 배율(%)(공용 NexaObjects.scaleOf · sizeAtScale · NexaFormat.scaleHtml)
    "원본 크기": "Original size", "크기 배율(%)": "Size scale (%)", "그림 크기를 원본 대비 %로(화면 확대/축소와는 다르다 - 그것은 오른쪽 아래 배율)": "Picture size as % of the original (not the screen zoom - that is the zoom at the bottom right)", "비율 고정": "Lock aspect ratio", "그림 파일을 읽지 못했습니다": "Could not read the image file",
    // ---- 0.26.56 속성 패널 공용 칸(nexa-shape.js sizeRows · orderRow - 세 편집기 같은 꼴)
    "가로세로 비율 고정": "Lock aspect ratio", "원본 크기 확인 중": "Checking original size", "배치 순서": "Arrange order", "그림 파일의 원래 픽셀 크기로(배율 100%)": "To the image file's original pixel size (100% scale)", "크기(mm)": "Size (mm)", "가로 × 세로(px)": "Width × height (px)", "가로 × 세로(mm)": "Width × height (mm)",
    "가로 (px)": "Width (px)", "세로 (px)": "Height (px)", "가로 (mm)": "Width (mm)", "세로 (mm)": "Height (mm)", "맞춤": "Align", "글과의 관계": "Relation to text", "글 세로 정렬": "Text vertical alignment", "기울기": "Slope", "뒤집기(↗)": "Flip (↗)",
    "그림 파일의 픽셀 크기 - 문단처럼 놓인 그림은 너비만 고치고 높이는 비율대로": "Pixel size of the image file - for a picture placed like a paragraph, change only the width and the height follows the ratio",
    "가로 배율(원본 대비 %)": "Horizontal scale (% of original)", "세로 배율(원본 대비 %)": "Vertical scale (% of original)",
    // ---- 0.26.57 맞춤 줄 · 메뉴 '맞춤 ›'(nexa-shape.js alignRow · alignMenu - 세 편집기 같은 꼴) · 끄는 중 알림
    "가로 가운데 맞춤": "Align center", "세로 가운데 맞춤": "Align middle", "가로 간격 같게": "Distribute horizontally", "세로 간격 같게": "Distribute vertically",
    "슬라이드에 맞춤": "Align to slide", "쪽에 맞춤": "Align to page", "맞출 개체를 고른 뒤 쓸 수 있습니다": "Select objects to align first",
    "둘 이상 고른 뒤 쓸 수 있습니다": "Select two or more first", "셋 이상 고른 뒤 쓸 수 있습니다": "Select three or more first",
    "켜면 둘 이상 고른 것도 슬라이드(쪽 본문)를 기준으로 맞추고, 간격은 양 끝까지 고르게 놓습니다": "When on, two or more objects are also aligned to the slide (page body), and distribution spreads them to both edges",
    "개체 자리를 아직 재지 못했습니다 - 잠시 뒤 다시 하세요": "Object positions are not measured yet - try again in a moment",
    "그림 파일의 픽셀 크기 - 자르기가 있으면 남은 부분이 배율 100%": "Pixel size of the image file - with cropping, the remaining part is 100%",
    "켜면 가로 · 세로를 같은 비율로(배율은 두 칸이 같은 값) · 끄면 따로": "On = width and height keep the same ratio (both scale boxes share one value) · off = separately",
    // ---- 0.26.58 개체 잠금(NexaShape.lockBtn · lockItem · lockCommand - 세 편집기 같은 글) · 슬라이드 굵기 pt · 차트 계열 색(NexaShape.seriesRow)
    "잠금 - 옮기기·크기·지우기를 막음": "Lock - prevents moving, resizing and deleting", "잠금 풀기": "Unlock", "잠금을 풀었습니다": "Unlocked",
    "잠갔습니다 - 옮기기·크기·지우기를 막습니다": "Locked - moving, resizing and deleting are blocked", "잠긴 개체입니다 - 잠금을 풀어야 고칠 수 있습니다": "This object is locked - unlock it to change it",
    "개체를 고른 뒤 쓸 수 있습니다": "Select an object first", "두께(pt)": "Thickness (pt)", "테두리(pt)": "Border (pt)", "액자 두께(pt) - 비우면 수준(약 2.25·중 4.5·강 7.5)": "Frame thickness (pt) - empty = by level (low 2.25 · mid 4.5 · high 7.5)",
    "계열 색": "Series colors", "기본 색": "Default color", "기본 색으로": "Default colors", "계열 색을 모두 기본 색(팔레트)으로": "Reset all series colors to the default palette",
    "빈 값·글자는 없는 값. 데이터는 종류가 바뀌어도 그대로.": "Empty cells and text are missing values. Data stays when the chart type changes.",
    // ---- 시트 화면 배율(탭마다 - 오른쪽 아래 배율 표시 메뉴 · sheet.js zoomMenu)
    "선택 영역에 맞춤": "Fit selection", "사용자 지정…": "Custom…", "확대/축소": "Zoom", "확대/축소 비율(%) - 10~400": "Zoom (%) - 10 to 400",
    "10 ~ 400 사이의 수를 적으세요": "Enter a number from 10 to 400",
    // 시작 페이지 가져오기 안내(가운데 <code>materials/</code> 로 글이 둘로 나뉜다) · 검토 페이지 종류 이름(없으면 일반 패턴 '템플릿 (\S+)' 에 걸려 'template 유형' 이 된다 - 사전이 패턴보다 먼저)
    "고르면 첫 덱이 그 파일에서 - 글·글머리·표·그림·차트·도형을 슬라이드 요소로 옮기고(시작용 내용 대신) 원본은 작업 공간": "When you pick one, the first deck is built from that file - its text, bullets, tables, images, charts and shapes become slide elements (instead of starter content) and the original is kept in the workspace's",
    "에 둡니다.": "folder.",
    "템플릿 유형": "Template type", "레이아웃 유형": "Layout type",
    // 공용 찾기·바꾸기 상자(search.js NexaSearch.box - 슬라이드 화면에서 번역된다)
    "찾을 내용": "Find", "바꿀 내용": "Replace with", "다음 찾기(Enter)": "Find next (Enter)", "이전(Shift+Enter)": "previous (Shift+Enter)", "닫기(Esc)": "Close (Esc)",
    "찾는 내용이 없습니다": "No matches", "바꿀 곳이 없습니다": "Nothing to replace",
  });
  en.patterns.push(
    [/^최대 (\d+)일$/, "max $1 days"], [/^이 덱의 링크(?: \((\d+)\))?$/, (m, n) => "Links for this deck" + (n ? ` (${n})` : "")],
    [/^공유 링크 목록을 읽지 못했습니다: (.*)$/, "Could not load share links: $1"], [/^회수하지 못했습니다: (.*)$/, "Could not revoke: $1"],
    // 0.25.156 편집 화면 링크 말풍선(title)
    [/^Ctrl\+클릭 = 슬라이드 (.+) 로 이동$/, "Ctrl+click = go to slide $1"], [/^Ctrl\+클릭 = (.+) 열기$/, "Ctrl+click = open $1"],
    // 하위 메뉴 맨 위 뒤로 단추('‹ ' + 묶음 이름 - nexa-shell.js openMenu) - 이름을 다시 번역한다(subOf 가 이 글에서 이름을 떼어 묶음 항목과 견준다)
    [/^‹ (.+)$/, (m, a) => "‹ " + t(a)],
    [/^(\d+)곳을 바꿨습니다 \(Ctrl\+Z 로 되돌리기\)$/, "Replaced $1 (Ctrl+Z to undo)"], [/^(\d+)곳을 바꿨습니다$/, "Replaced $1"],
  );
  // ---- 묶음 130: i18n_scan 에 남은 화면 문구(시작 페이지 추천 · 세션 권한 · 첨부 · 튜토리얼 · 요청 기록 찾기 · 변경 탭 시각)
  Object.assign(en.dict, {
    "추천": "Recommended", "추천 7개만 보기": "Show only the 7 recommended",
    "추가 읽기 폴더 허용": "Allow extra read folders", "도구 실행 허용": "Allow running tools",
    "추가 읽기 폴더 허용(작업 공간마다 관리자가 등록한 폴더를 읽기 전용으로)": "Allow extra read folders (folders an admin registered for each workspace, read-only)",
    "도구 실행 허용(작업 공간마다 관리자가 등록한 도구를 nexa.py tool 로)": "Allow running tools (tools an admin registered for each workspace, via nexa.py tool)",
    "세션 권한 - 웹 세션에 열 수 있는 추가 읽기 폴더 · 도구 등록(관리자)": "Session permissions - register extra read folders and tools a web session may use (admin)",
    "그림 붙여넣기(Ctrl+V) · 끌어다 놓기 · 파일 고르기 - 만들 때 작업 공간 materials/ 에 두고 BRIEF.md 에 적는다": "Paste an image (Ctrl+V) · drag and drop · choose a file - on create it goes to the workspace materials/ folder and is listed in BRIEF.md",
    "한 줄에 하나 - 파일 경로, 웹 주소, 메모 · 그림·파일은 붙여넣기(Ctrl+V)·끌어다 놓기·＋ 첨부": "One per line - file path, URL, note · paste (Ctrl+V), drag and drop or ＋ attach images and files",
    "모드: 글자를 바로 고치고, 서식 줄로 굵게·색·크기를 바꿉니다. 서식 줄은 요소 종류마다 자주 쓰는 설정(글머리 종류·표 행/열·도형 종류·그림 효과·링크·그림자·회전)을 바로 보입니다. 저장은 자동입니다.":
      "mode: edit text directly and change bold, color and size from the format bar. The format bar shows the settings used most for each element type (bullet type, table rows/columns, shape type, image effects, link, shadow, rotation). Saving is automatic.",
    ": 글 안에": ": in text,", "첨자 ·": "sub/superscript ·",
    "글자 링크, 숨김 슬라이드·구분(섹션), 도형 테두리 점선, 액자 색, 표 셀별 채움·테두리·격자, 차트에 누적 가로·100% 누적·콤보(막대+선, 보조 축)·축 제목·숫자 형식 - 모두 PPTX 로 그대로 나갑니다.":
      "text links, hidden slides and sections, dashed shape borders, frame colors, per-cell table fill, borders and grid, stacked bar, 100% stacked and combo charts (bar + line, secondary axis), axis titles and number formats - all exported to PPTX as is.",
  });
  en.patterns.push(
    [/^(\d+)시간$/, "$1 h"], [/^(\d+)일$/, "$1 days"],  // 변경 탭 · 요청 목록의 지난 시간(nexa-side.js ago - '분' 은 앞에 있음)
    [/^추천 - (.+) \(점수 ([\d.]+)\)$/, (m, a, s) => "Recommended - " + a.split(" · ").map((x) => {
      let k = x.match(/^만든 작업 공간 (\d+)개$/); if (k) return `${k[1]} workspace(s) created`;
      k = x.match(/^미리 보기 (\d+)회$/); if (k) return `${k[1]} preview(s)`;
      k = x.match(/^(.+) 와 비슷한 색$/); if (k) return `colors similar to ${k[1]}`;
      return t(x);
    }).join(" · ") + ` (score ${s})`],
    [/^맨 위 (\d+)개는 추천 - 만든 작업 공간\(높음\)·미리 보기\(중간\)·그와 비슷한 색\(낮음\)으로 점수를 매겨 새로 고칠 때마다 다시 뽑습니다$/,
      "The top $1 are recommended - scored by workspaces created (high) · previews (medium) · similar colors (low), picked again on every refresh"],
    [/^맨 위 (\d+)개는 추천 - 만든 작업 공간\(높음\) · 미리 보기\(중간\) · 그와 비슷한 색\(낮음\)으로 점수를 매기고 새로 고칠 때마다 다시 뽑습니다\(색이 거의 같은 템플릿은 하나만\)$/,
      "The top $1 are recommended - scored by workspaces created (high) · previews (medium) · similar colors (low) and picked again on every refresh (only one of templates with nearly the same colors)"],
    [/^내용·답으로 찾기 - 기본 퍼지\(띄어쓰기·한두 글자 차이 허용\) · #4 = (.+) 4, #4,5,7-10 = 여러 개$/,
      (m, a) => `Search content and replies - fuzzy by default (spacing and 1–2 letter differences allowed) · #4 = ${t(a).toLowerCase()} 4, #4,5,7-10 = several`],
  );
  // 표와 글이 섞인 HTML 을 슬라이드에 나눠 붙일 때(F2) - 조각은 " · " 로 나뉘어 따로 번역된다
  en.patterns.push(
    [/^표 (\d+)개와 글 상자 (\d+)개를 차례로 붙였습니다$/, "Pasted $1 table(s) and $2 text box(es) in order"],
    [/^표 (\d+)개, 글 상자 (\d+)개, 그림 (\d+)개를 차례로 붙였습니다$/, "Pasted $1 table(s), $2 text box(es) and $3 picture(s) in order"],  // 페이지 본문 그림(F4)
    [/^큰 표는 (.+)까지만 넣었습니다$/, (m, a) => `Large tables were cut to ${a.replace(/(\d+)행 × (\d+)열/g, "$1 rows × $2 columns")}`],
    [/^그림 (\d+)개는 넣지 않았습니다\(그림만 따로 복사해 붙이세요\)$/, "Left out $1 picture(s) (copy the pictures separately and paste them)"],
  );
  // 페이지 · 시트의 붙여넣기 알림 · 골라 붙여넣기 창(PG-172 - page.html · sheet.html 의 번역 범위에 #toast · .nxc-back 을 더했다) · 클립보드 누락 P3 1차(F13 · F17 · F18 · F20 · F25)
  Object.assign(en.dict, {
    "PowerPoint 도형 그대로 - 편집할 수 있는 요소로": "The PowerPoint shapes as they are - as editable elements",
    "PowerPoint 고유 형식 주고받기가 꺼져 있습니다 - 그림 · 글로 붙여 주세요": "Exchanging PowerPoint's own format is turned off - paste as a picture or as text",
    "차트는 그림으로 넣었습니다 - 이 화면에는 차트 개체가 없습니다": "The chart was inserted as a picture - this screen has no chart objects",
    "범위가 커서 그림 · PowerPoint 표 형식은 싣지 않았습니다 - 다른 프로그램에는 글 · HTML 표로 붙습니다": "The range is large, so no picture or PowerPoint table format was added - other programs get text and an HTML table",
    "범위가 커서 Excel 형식은 싣지 않았습니다 - Excel 에는 HTML 표로 붙습니다(수식은 값으로)": "The range is large, so no Excel format was added - Excel gets an HTML table (formulas become values)",
    "복사한 것이 커서 PowerPoint 고유 형식은 싣지 않았습니다 - PowerPoint 에는 그림 · HTML 로 붙습니다": "What you copied is large, so PowerPoint's own format was not added - PowerPoint gets a picture or HTML",
    "개체를 고른 채라 본문의 마지막 커서 자리에 붙였습니다": "Objects were selected, so it was pasted at the last cursor position in the body",
    "그림을 넣었습니다": "Inserted the picture",
    "그림을 넣을 자리에 커서를 두세요": "Put the cursor where the picture should go",
    "png · jpg · gif 그림만 넣을 수 있습니다": "Only png, jpg and gif pictures can be inserted",
  });
  en.patterns.push(
    [/^시트 연결 (\d+)개는 끊고 값만 붙였습니다$/, "Cut $1 sheet link(s) and pasted only the values"],
    [/^그림 (\d+)개는 가져오지 못했습니다$/, "Could not bring in $1 picture(s)"],
    [/^그림 (\d+)개는 가져오지 못했습니다\(다른 기기의 클립보드 · 지원하지 않는 형식\) - 그림만 따로 복사해 붙이세요$/, "Could not bring in $1 picture(s) (clipboard of another device · unsupported format) - copy the pictures separately and paste them"],
    [/^개체 (\d+)개를 붙였습니다$/, "Pasted $1 object(s)"],
    [/^개체 (\d+)개를 붙였습니다 - (\d+)개는 (페이지|시트)에 없는 종류라 뺐습니다$/, (m, a, b, w) => `Pasted ${a} object(s) - left out ${b} of a kind the ${w === "시트" ? "sheet" : "page"} does not have`],
    [/^개체 (\d+)개를 붙였습니다 - (\d+)개는 화면 사이에 옮길 수 없는 종류(?:\((.+)\))?라 뺐습니다$/, (m, a, b, k) => `Pasted ${a} object(s) - left out ${b} of a kind that cannot move between screens${k ? ` (${k})` : ""}`],
    [/^그림 (\d+)개를 넣었습니다$/, "Inserted $1 pictures"],
    [/^그림 (\d+)개를 (\S+) 에 넣었습니다 - 끌어 옮기기 · 모서리로 크기 · Delete 로 지우기$/, "Inserted $1 picture(s) at $2 - drag to move · corners to resize · Delete to remove"],
    [/^개체가 시트 한도\(행 ([\d,]+) · 열 ([\d,]+)\)를 넘어 끝까지 행 · 열을 늘리지 못했습니다$/, "The object goes past the sheet limit ($1 rows · $2 columns) - could not add rows · columns to its end"],  // sheet.js growDraws
    [/^행\/열을 바꿔 붙이며 수식 (\d+)개는 값으로 붙였습니다$/, "Transposed - pasted $1 formula(s) as values"],  // PG-165 sheet.js spLost
    [/^표 칸에 붙였습니다 - 바꾸지 못한 것: (.+)$/, (m, a) => "Pasted into the table cells - could not keep: " + a.split(" · ").map((x) => (x === "병합" ? "merged cells" : x === "그림" ? "pictures" : x === "칸 서식" ? "cell formatting" : t(x))).join(" · ")],  // PG-158 · F14 page.js pasteGrid
    [/^PowerPoint 도형을 붙였습니다 - 바꾸지 못한 것: (.+)$/, (m, a) => "Pasted the PowerPoint shapes - could not convert: " + a.split(" · ").map(t).join(" · ")],  // 묶음 = 종류 이름 목록 → 조각 번역
    // 묶음 = 사용자 글(링크 주소) - "whole" = 조각 번역보다 먼저 · 묶음은 번역하지 않는다(i18n.js tr1 · PG-172i)
    [/^찾을 수 없는 링크 대상: (.+)$/, "Link target not found: $1", "whole"],
    [/^열 수 없는 링크 주소: (.+)$/, "Cannot open link address: $1", "whole"],
  );
  // 클립보드 P3 2차(PG-163 · F19 - 페이지 본문에 붙인 웹 그림을 받지 못해 주소 그대로)
  en.patterns.push(
    [/^외부 주소 그대로 둔 그림 (\d+)개\(오프라인에서는 보이지 않습니다\)$/, "Kept $1 picture(s) at their web address (they will not show offline)"],
  );
  // 클립보드 누락 2차(PG-180 · F23)
  Object.assign(en.dict, {
    "글 편집 중에는 그림을 넣을 수 없습니다 - 편집을 끝낸 뒤(Esc) 붙이세요": "Pictures cannot be inserted while editing text - finish editing (Esc), then paste",
    "고치는 사이 이 도형이 없어져 글을 넣지 못했습니다": "The shape was removed while you were editing - the text was not applied",  // 시트 도형 글 그 자리 편집(PG-129)
  });
  en.patterns.push(
    [/^차트 (\d+)개는 그림으로 붙였습니다$/, "Pasted $1 chart(s) as pictures"],
    [/^차트 (\d+)개는 그림으로 붙였습니다 · 그림 (\d+)개는 가져오지 못했습니다$/, "Pasted $1 chart(s) as pictures · could not bring in $2 picture(s)", "whole"],  // whole = 조각(" · ") 번역보다 먼저 - 합친 문구 그대로(clip222 8c')
  );
  // 미리보기를 이미지로 복사(NexaClip.shotItems - 슬라이드 썸네일 · PowerPoint 렌더 미리보기)
  Object.assign(en.dict, {
    "선명한 이미지로 복사(100%)": "Copy as sharp image (100%)", "썸네일 이미지로 복사(보이는 크기)": "Copy as thumbnail image (shown size)", "이미지를 만드는 중…": "Making the image…",
    "이 주소에서는 클립보드에 그림을 쓸 수 없습니다(https 또는 localhost 에서만 됩니다)": "Images cannot be written to the clipboard at this address (https or localhost only)",
    "클립보드에 쓰지 못했습니다 - 권한이 거절되었습니다(창에 초점이 있는지 · 주소 표시줄의 클립보드 권한을 확인하세요)": "Could not write to the clipboard - permission denied (check that the window has focus and the clipboard permission in the address bar)",
    "그림이 없습니다": "No image", "그림 크기를 맞추지 못했습니다": "Could not resize the image", "저장하지 못해 그릴 수 없습니다": "Could not save, so the slide cannot be drawn",
    "Chrome/Edge 가 없어 그림을 만들 수 없다": "Chrome/Edge is not installed on the server, so the image cannot be made", "그림을 만드는 중이다 - 잠시 뒤 다시": "Another image is being made - try again shortly",
    "그림을 만드는 데 너무 오래 걸렸다": "Making the image took too long", "page 는 0 부터의 쪽 번호": "page must be a page number from 0", "box 가 필요하다(쪽 크기 px)": "box (page size in px) is required",
  });
  en.patterns.push(
    [/^이미지를 복사했습니다\((\d+) × (\d+)\)$/, "Copied the image ($1 × $2)"], [/^PowerPoint 렌더 (\d+)$/, "PowerPoint render $1"],
    [/^이미지를 만들지 못했습니다 - (.+)$/, (m, a) => `Could not make the image - ${t(a)}`], [/^클립보드에 쓰지 못했습니다 - (.+)$/, (m, a) => `Could not write to the clipboard - ${t(a)}`],
    [/^렌더 그림을 읽지 못했습니다 - HTTP (\d+)$/, "Could not read the rendered image - HTTP $1"],
  );
  // 0.25.245 색 · 글꼴 · 크기 공용화(PG-194) - 분리형 단추 · 색 창(최근 쓴 색 · 직접 고르기 · #hex · 투명도) · 크기 칸(pt) · 선 모양 · 표 테두리 마지막 설정
  Object.assign(en.dict, {
    "마지막 설정": "last setting", "색 고르기": "Pick a color", "최근 쓴 색": "Recent colors", "표준 색": "Standard colors", "테두리 - 모든·바깥·아래·없음": "Border - all · outside · bottom · none", "직접 고르기": "Custom", "색 직접 고르기": "Pick a custom color",
    "색 값(#RRGGBB)": "Color value (#RRGGBB)", "색 값 #RRGGBB - Enter 로 적용": "Color value #RRGGBB - Enter to apply", "이 색 쓰기": "Use this color",
    "투명도": "Transparency", "투명도(%) - 0 = 불투명": "Transparency (%) - 0 = opaque", "지금 색에 이 투명도만 적용": "Apply only this transparency to the current color",
    "글자 크기(pt)": "Font size (pt)", "크게(목록의 다음 크기)": "Larger (next size in the list)", "크게": "Larger", "작게(목록의 앞 크기)": "Smaller (previous size in the list)", "작게": "Smaller",
    "글자 크기(pt) - PowerPoint 와 같은 단위(저장은 px = pt ÷ 0.75)": "Font size (pt) - same unit as PowerPoint (stored as px = pt ÷ 0.75)",
    "셀 글자 크기(pt) - 비우면 표 기본": "Cell font size (pt) - empty = table default",
    "형광펜": "Highlight", "채움 색": "Fill color", "표 선 색": "Table line color", "배경(채우기)": "Background (fill)", "테마 색": "Theme colors",
    "다른 색 고르기(테마 색 · 표준 색 · 직접 고르기 · 투명도)": "More colors (theme · standard · custom · transparency)",
    "색 없음(기본 글자색)": "No color (default text color)", "색 없음(기본)": "No color (default)", "형광 없음": "No highlight", "채우기 없음": "No fill", "배경 없음": "No background", "자동(지정 안 함)": "Automatic (not set)",
    "선 굵기": "Line width", "선 모양(굵기 · 모양)": "Line style (width · dash)", "마지막 선 모양(굵기 · 모양)": "Last line style (width · dash)", "선 굵기 · 모양 고르기": "Choose line width · dash",
    "마지막 테두리": "Last border", "적용할 변 고르기": "Choose the sides to apply", "선 적용": "Apply lines", "테두리 ▾": "Borders ▾", "셀 테두리 ▾(선 모양 · 적용할 변)": "Cell borders ▾ (line style · sides)",
    "모든 테두리": "All borders", "바깥 테두리": "Outside borders", "아래 테두리": "Bottom border",
    "고른 글에 적용 · Esc 로 끝": "Applies to the selected text · Esc to finish",
    "투명도 % (0 = 불투명 - 페이지 · 시트 그림과 같은 뜻)": "Transparency % (0 = opaque - same meaning as page and sheet pictures)",
    "0 = 불투명(그대로) - 페이지 · 시트 그림과 같은 뜻": "0 = opaque (unchanged) - same meaning as page and sheet pictures",
    // ---- 시트 수식 입력줄 펼치기 · 접기 · 높이(sheetfxbar.js)
    "수식 입력줄": "Formula bar", "수식 입력줄 펼치기": "Expand formula bar", "수식 입력줄 접기": "Collapse formula bar",
    "수식 입력줄 펼치기 (Ctrl+Shift+U)": "Expand formula bar (Ctrl+Shift+U)", "수식 입력줄 접기 (Ctrl+Shift+U)": "Collapse formula bar (Ctrl+Shift+U)",
    "끌어서 입력줄 높이 조절(줄 단위) · 두 번 눌러 3줄 · ↑ ↓ 키로도": "Drag to resize the formula bar (by lines) · double-click for 3 lines · or use ↑ ↓",
    "값 또는 = 로 시작하는 수식": "A value or a formula starting with =",
    "수식 입력줄 높이(줄 수)": "Formula bar height (lines)",
    // ---- 시트 지금 계산 · 계산 옵션(sheet.js calcNow · setCalcMode - 엑셀 수식 → 계산 그룹)
    "계산 옵션: 수동 - 고쳐도 딸린 수식은 다시 계산하지 않습니다(F9 지금 계산 · Shift+F9 시트 계산)": "Calculation options: Manual - dependent formulas are not recalculated when you edit (F9 Calculate Now · Shift+F9 Calculate Sheet)",
    "계산 옵션: 자동 - 고칠 때마다 다시 계산합니다": "Calculation options: Automatic - recalculates on every edit",
    // ---- 시트 자동 채우기 옵션 · 빠른 채우기(sheet.js fillOpt* · sheetfill.js - 엑셀 한국어판 · 영어판 문구 그대로)
    "자동 채우기 옵션": "Auto Fill Options", "자동 채우기 옵션 (Alt+Shift+F10)": "Auto Fill Options (Alt+Shift+F10)",
    "연속 데이터 채우기": "Fill Series", "서식만 채우기": "Fill Formatting Only", "서식 없이 채우기": "Fill Without Formatting", "빠른 채우기": "Flash Fill",
    "일 단위 채우기": "Fill Days", "평일 단위 채우기": "Fill Weekdays", "월 단위 채우기": "Fill Months", "연 단위 채우기": "Fill Years",
    "빠른 채우기 패턴을 찾지 못했습니다": "Flash Fill didn't find a pattern",
  });
  // 페이지 편집기 DOCX 충실도(문단 · 글자 · 목록 · 머리말 대화 상자의 알림 - 편집기는 #toast 만 번역)
  Object.assign(en.dict, {
    "문단에 커서를 두고 여세요": "Place the cursor in a paragraph first",
    "본문에 커서를 두고 넣으세요": "Place the cursor in the body first",
    "본문 목록 문단에 커서를 두고 여세요": "Place the cursor in a list paragraph in the body first",
    // 참조 - 책갈피 · 문서 안 링크 · 상호 참조 · 캡션 번호
    "참조": "References", "참조 - 책갈피 달기 · 문서 안 링크(#책갈피) · 상호 참조(제목 · 책갈피의 글 또는 쪽 번호) · 캡션 번호(그림 n · 표 n). Ctrl+누르면 그 자리로 갑니다. Word 의 책갈피 · REF/PAGEREF · SEQ 필드로 나갑니다":
      "References - bookmarks · links within the document (#bookmark) · cross-references (text or page number of a heading or bookmark) · caption numbers (Figure n · Table n). Ctrl+click jumps there. Exported as Word bookmarks and REF/PAGEREF/SEQ fields",
    "참조 - 책갈피 · 문서 안 링크 · 상호 참조": "References - bookmarks · internal links · cross-references", "책갈피…": "Bookmark…", "문서 안 링크": "Link within document",
    "상호 참조 - 글": "Cross-reference - text", "상호 참조 - 쪽 번호": "Cross-reference - page number", "캡션 번호 - 그림 n": "Caption number - Figure n", "캡션 번호 - 표 n": "Caption number - Table n",
    "책갈피 · 제목 문단이 없습니다": "No bookmarks or headings", "책갈피": "Bookmark", "책갈피는 문단 하나에 커서를 두고 답니다": "Place the cursor in a single paragraph to add a bookmark",
    "본문 · 표 칸의 문단에만 책갈피를 달 수 있습니다": "Bookmarks can only be added to body or table cell paragraphs",
    "책갈피 이름(글자 · 숫자 · _ · 40자 이하 · 비우면 뗍니다) - 문서 안 링크 · 상호 참조가 이 문단을 가리킵니다": "Bookmark name (letters · digits · _ · up to 40 · empty removes it) - internal links and cross-references point to this paragraph",
    "책갈피 이름은 글자나 _ 로 시작하고 글자 · 숫자 · _ 만 씁니다(40자 이하)": "A bookmark name starts with a letter or _ and uses only letters, digits and _ (up to 40)",
    "넣을 자리에 커서를 두세요": "Place the cursor where it should go",
    "삽입": "Insert", "삽입 - 목차 · 기호 · 책갈피 · 문서 안 링크 · 상호 참조 · 캡션 번호": "Insert - contents · symbols · bookmarks · internal links · cross-references · captions", "기호…": "Symbol…", "목차 넣기": "Table of contents",
    "스타일 관리…": "Manage styles…", "문단 스타일 - 목록 끝 '스타일 관리…' = 새 스타일 · 고치기 · 지우기": "Paragraph style - 'Manage styles…' at the end of the list = new · modify · delete",
    // 스타일 창 · 서식 복사
    "스타일…": "Styles…", "스타일": "Styles", "새 스타일 (지금 문단에서)": "New style (from this paragraph)", "기준 스타일": "Based on", "물려받음": "Inherited",
    "(없음 - 바탕 스타일)": "(none - base style)", "기울임": "Italic",
    "크기 (pt)": "Size (pt)", "앞 간격 (pt)": "Space before (pt)", "뒤 간격 (pt)": "Space after (pt)", "줄 간격 (배수)": "Line spacing (multiple)", "들여쓰기 (mm)": "Indent (mm)", "첫 줄 (mm)": "First line (mm)",
    "스타일 - 목록 · 새 스타일(지금 문단 서식에서) · 고치기(글꼴 · 크기 · 굵게 · 색 · 정렬 · 간격 · 줄 간격 · 들여쓰기) · 이름 바꾸기 · 지우기. 고치면 그 스타일을 쓰는 문단이 모두 바뀝니다":
      "Styles - list · new style (from this paragraph's formatting) · modify (font · size · bold · color · alignment · spacing · line spacing · indent) · rename · delete. Changing a style updates every paragraph that uses it",
    "커서 문단의 서식(스타일 · 정렬 · 간격 · 들여쓰기 · 글자 굵게 · 기울임 · 색 · 크기 · 글꼴)으로 새 스타일을 만들고 그 문단에 적용합니다": "Create a new style from the formatting of the paragraph at the cursor and apply it to that paragraph",
    "새 스타일 이름 - 커서 문단의 서식으로 만들고 그 문단에 적용합니다": "New style name - created from the paragraph at the cursor and applied to it", "새 스타일": "New style",
    "스타일을 고쳤습니다 - 이 스타일을 쓰는 문단이 모두 바뀝니다": "Style updated - every paragraph using it changes", "같은 이름의 스타일이 있습니다": "A style with that name already exists",
    "이름을 적어 주세요": "Enter a name", "색은 #RRGGBB 나 테마 색 이름으로 적어 주세요": "Enter the color as #RRGGBB or a theme color name", "문단에 커서를 두고 만드세요": "Place the cursor in a paragraph first",
    "서식 복사 - 커서 글의 글자 서식과 문단 서식을 다음에 고르는 글에 붙입니다(한 번 누르면 한 번 · 두 번 누르면 계속 · Esc 끝)": "Format painter - copies the character and paragraph formatting at the cursor to the next text you select (click = once · double-click = keep painting · Esc ends)",
    "서식 복사(계속) - 글을 고를 때마다 붙입니다 · Esc 끝": "Format painter (sticky) - applies each time you select text · Esc to end", "서식 복사 - 붙일 글을 고르세요(누르면 그 낱말) · Esc 취소": "Format painter - select the text to format (click = that word) · Esc to cancel",
    "서식을 가져올 글에 커서를 두세요": "Place the cursor in the text whose formatting you want to copy",
    // 기호 삽입 창(공용 nexa-symbols.js)
    "기호": "Symbols", "수학": "Math", "통화": "Currency", "괄호": "Brackets", "단위": "Units", "원문자": "Enclosed", "그리스": "Greek",
    "최근 쓴 기호가 없습니다": "No recently used symbols",
    "기호 넣기 - 화살표 · 수학 · 통화 · 괄호 · 단위 · 원문자 · 최근 쓴 것. 누를 때마다 커서 자리에 넣습니다(Esc 닫기)": "Insert symbol - arrows · math · currency · brackets · units · enclosed · recent. Each click inserts at the cursor (Esc closes)",
    // 글자 수 창
    "글자 수": "Word count", "표 칸 포함": "Include table cells", "각주 · 미주 · 글 상자 포함": "Include footnotes, endnotes and text boxes", "낱말": "Words",
    "글자 (공백 포함)": "Characters (with spaces)", "글자 (공백 제외)": "Characters (no spaces)", "표 칸": "Table cells",
    "쪽 수는 이 화면의 쪽 나눔 기준 · 낱말은 빈칸으로 나눈 수(한국어는 어절) · 머리말 · 꼬리말은 세지 않습니다": "Pages follow this screen's pagination · words are split on spaces · headers and footers are not counted",
    // 표 - 행 나눔 · 칸 글 방향 · 칸 여백 네 변
    "행을 쪽에서 나누지 않기 (Word)": "Don't split row across pages (Word)", "칸 글 세로로": "Vertical cell text", "칸 여백 (위 · 오른쪽 · 아래 · 왼쪽)…": "Cell margins (top · right · bottom · left)…",
    "칸 여백 (mm · 0~10) - 위, 오른쪽, 아래, 왼쪽 · 숫자 하나면 네 변 같게 · 비우면 표의 칸 여백": "Cell margins (mm · 0-10) - top, right, bottom, left · one number = all sides · empty = table margins", "칸 여백": "Cell margins",
    "0~10 의 수를 하나 또는 넷(위, 오른쪽, 아래, 왼쪽) 적어 주세요": "Enter one or four numbers 0-10 (top, right, bottom, left)",
    // 쪽 설정 - 쪽 배경색 · 쪽 테두리 · 줄 번호
    "쪽 배경색": "Page color", "없음 (흰색)": "None (white)", "쪽 테두리": "Page border", "이중선": "Double", "굵기 (pt)": "Width (pt)", "색 #RRGGBB": "Color #RRGGBB",
    "매 줄": "Every line", "5줄마다": "Every 5 lines", "10줄마다": "Every 10 lines", "쪽마다 다시": "Restart each page", "이어서": "Continuous", "구역마다 다시": "Restart each section", "Word 에서 보임": "Shown in Word",
    "줄 번호는 화면에 그리지 않고 Word 로 내보냅니다": "Line numbers are not drawn on screen; they are exported to Word",
    "쪽 배경색은 #RRGGBB 로 적어 주세요": "Enter the page color as #RRGGBB", "쪽 테두리 굵기는 0.25~6 pt, 색은 #RRGGBB 로 적어 주세요": "Page border width must be 0.25-6 pt and the color #RRGGBB", "http(s):// · mailto: 로 시작하는 주소나 #책갈피만 걸 수 있습니다": "Only http(s)://, mailto: addresses or #bookmark can be linked",
  });
  en.patterns.push(
    [/^'(.+)' 책갈피가 이미 다른 문단에 있습니다$/, "Bookmark '$1' is already on another paragraph", "whole"],
    [/^가리키는 책갈피 · 제목이 없습니다: (.+)$/, "The bookmark or heading no longer exists: $1", "whole"],
    [/^그런 책갈피 · 제목이 없습니다: (.+)$/, "No such bookmark or heading: $1", "whole"],
  );
  // 분리형 단추 · 크기 칸의 풍선말(title · aria-label = "<이름> - <값>") - 묶음 = 이름 + 값이라 조각(' · ') 번역보다 먼저(whole) · 이름과 값을 따로 번역한다
  en.patterns.push(
    [/^(.+) - 마지막 설정 다시 적용$/, (m, a) => `${t(a)} - reapply the last setting`, "whole"],
    [/^(.+) - 고르기$/, (m, a) => `${t(a)} - choose`, "whole"],
    [/^(.+) - 지금 (.+) \(색 고르기\)$/, (m, a, b) => `${t(a)} - now ${t(b)} (pick a color)`, "whole"],
    [/^(.+) - 목록$/, (m, a) => `${t(a)} - list`, "whole"],
    [/^(.+\(pt\)(?: - .+)?) 목록$/, (m, a) => `${t(a)} list`, "whole"],
    [/^((?:가로|세로) 배율\(원본 대비 %\)) 목록$/, (m, a) => `${t(a)} list`, "whole"],  // 그림 배율 칸(NexaFormat.scaleHtml) 목록 aria-label
    [/^(\d+) × (\d+) px · 자른 뒤 (\d+) × (\d+) px$/, "$1 × $2 px · cropped $3 × $4 px"],  // 시트 그림 원본 크기(자르기가 있을 때)
    [/^(.+?) - (#[0-9a-fA-F]{3,8}|[a-z][a-z0-9-]*|[\d.]+pt · .+|(?:모두|바깥|안쪽|위|아래|왼쪽|오른쪽|지우기) · (?:[\d.]+pt.*|없음)|마지막 설정)$/, (m, a, b) => `${t(a)} - ${t(b)}`, "whole"],
    [/^기본 \((.+)\)$/, "Default ($1)"],
  );
  // ---- 시트 XLSX 충실도(feat/sheet-xlsx-fidelity) - 칸 링크 · 정렬 · 탭 · 무늬 · 유효성 · 페이지 설정 · 보호 · 그룹
  Object.assign(en.dict, {
    "링크…": "Link…", "속성…": "Properties…", "링크 고치기…": "Edit link…", "보일 글": "Text to display", "Ctrl+클릭 = 링크로 이동": "Ctrl+click = follow the link",
    "링크 주소 - https://… · mailto:… · #탭!A1 · #A1 · #이름 (비우면 링크를 지웁니다)": "Link address - https://… · mailto:… · #Sheet!A1 · #A1 · #name (empty removes the link)",
    "균등 분할": "Distributed", "들여쓰기": "Indent", "글 회전": "Text rotation", "세로 쌓기": "Stacked", "셀에 맞춤": "Shrink to fit", "도 - 위로 + · 아래로 −": "degrees - up + · down −",
    "첨자": "Script", "위 첨자": "Superscript", "아래 첨자": "Subscript",
    "데이터 유효성 검사…": "Data validation…", "유효성 지우기(고른 범위)": "Clear validation (selection)", "고른 범위에 유효성 규칙이 없습니다": "No validation rules in the selection",
    "모든 값": "Any value", "정수": "Whole number", "소수": "Decimal", "목록": "List", "날짜": "Date", "글 길이": "Text length", "사용자 지정(수식)": "Custom (formula)",
    "사이": "between", "사이 밖": "not between", "설정": "Settings", "제한 대상": "Allow", "조건": "Data", "최솟값": "Minimum", "최댓값": "Maximum", "수식 =": "Formula =",
    "빈 칸 무시": "Ignore blank", "칸 안 드롭다운": "In-cell dropdown", "입력 메시지": "Input message", "칸을 고르면 보이기": "Show when the cell is selected",
    "오류 메시지": "Error alert", "맞지 않는 값을 넣으면 알리기": "Show an alert after invalid data is entered", "중지": "Stop",
    "모두 지우기": "Clear all", "데이터 유효성": "Data validation", "목록 원본을 적으세요": "Enter the list source", "수식을 적으세요": "Enter a formula", "값을 적으세요": "Enter a value", "최댓값을 적으세요": "Enter the maximum",
    "모든 값은 입력 메시지가 있을 때만 남깁니다": "'Any value' is kept only with an input message", "목록에 있는 값": "a value from the list",
    "쉼표로 항목(대기,진행,완료) 또는 = 로 범위(=$D$1:$D$5 · ='코드'!A2:A20)": "Items separated by commas (todo,doing,done) or a range with = (=$D$1:$D$5 · ='Codes'!A2:A20)",
    "날짜는 2026-01-31 처럼 · 엑셀 일련번호 · 참조($A$1)": "Dates like 2026-01-31 · Excel serial number · reference ($A$1)", "시간은 9:30 처럼 · 하루의 몫(0.5) · 참조": "Times like 9:30 · fraction of a day (0.5) · reference",
    "참 · 거짓을 내는 수식 - 범위 왼쪽 위 칸 기준(예: =ISNUMBER(A1))": "A formula returning TRUE/FALSE - relative to the top-left cell (e.g. =ISNUMBER(A1))",
    "페이지 설정…": "Page setup…", "방향": "Orientation", "용지": "Paper", "배율": "Scaling", "한 쪽에 맞춤 - 가로": "Fit to - wide", "× 세로": "× tall", "0 = 자동": "0 = automatic",
    "여백 (cm)": "Margins (cm)", "머리글": "Header", "바닥글": "Footer", "머리글 / 바닥글": "Header / footer",
    "엑셀 코드 - &L 왼쪽 · &C 가운데 · &R 오른쪽 · &P 쪽 번호 · &N 전체 쪽 · &D 날짜 · &F 파일 이름 · &A 탭 이름": "Excel codes - &L left · &C center · &R right · &P page number · &N total pages · &D date · &F file name · &A sheet name",
    "인쇄 영역": "Print area", "반복할 행": "Rows to repeat", "반복할 열": "Columns to repeat", "쪽 나누기 - 이 행 뒤": "Page breaks - after row", "이 열 뒤": "after column", "열 번호(A = 1)": "Column number (A = 1)",
    "눈금선 인쇄": "Print gridlines", "행/열 머리글 인쇄": "Print row/column headings", "엑셀로 내보낼 때 쓰입니다 · Enter = 확인 · Esc = 닫기": "Used when exporting to Excel · Enter = OK · Esc = close",
    "인쇄 영역은 A1:F30 꼴로 적으세요": "Enter the print area like A1:F30", "반복할 행은 1:2 꼴로 적으세요": "Enter rows to repeat like 1:2", "반복할 열은 A:B 꼴로 적으세요": "Enter columns to repeat like A:B",
    "시트 보호…": "Protect sheet…", "시트 보호 해제": "Unprotect sheet", "수식 숨김": "Hidden (formula)", "시트를 보호해야 효과가 있습니다(탭 오른쪽 메뉴 '시트 보호…')": "Takes effect only when the sheet is protected (tab menu 'Protect sheet…')",
    "잠긴 셀 선택": "Select locked cells", "잠기지 않은 셀 선택": "Select unlocked cells", "셀 서식": "Format cells", "열 서식": "Format columns", "행 서식": "Format rows", "열 삽입": "Insert columns", "행 삽입": "Insert rows",
    "하이퍼링크 삽입": "Insert hyperlinks", "열 삭제": "Delete columns", "행 삭제": "Delete rows", "자동 필터 사용": "Use AutoFilter", "피벗 테이블": "PivotTables", "개체 편집": "Edit objects", "시나리오 편집": "Edit scenarios",
    "이 시트의 모든 사용자에게 허용할 내용": "Allow all users of this sheet to", "보호": "Protect",
    "잠긴 칸(셀 서식 → 보호 → 잠금 - 기본)은 고칠 수 없습니다. 암호는 걸지 않습니다(엑셀에서 연 사람도 바로 해제할 수 있습니다)": "Locked cells (Format cells → Protection → Locked - the default) cannot be edited. No password is set (anyone opening it in Excel can unprotect it)",
    "보호된 시트의 잠긴 칸입니다 - 탭 오른쪽 메뉴 '시트 보호 해제' 뒤에 고치세요": "This cell is locked on a protected sheet - unprotect it from the tab menu first",
    "암호가 있어 해제할 수 없습니다 - 엑셀에서 암호로 해제하세요(보호는 그대로 둡니다)": "Password protected - unprotect it in Excel with the password (protection is kept)",
    "그룹": "Group", "행 그룹": "Group rows", "열 그룹": "Group columns", "행 그룹 해제": "Ungroup rows", "열 그룹 해제": "Ungroup columns", "행 그룹 접기": "Collapse row group", "행 그룹 펴기": "Expand row group",
    "열 그룹 접기": "Collapse column group", "열 그룹 펴기": "Expand column group", "행 수준까지 보이기": "Show row levels", "열 수준까지 보이기": "Show column levels",
    "고른 범위에 그룹이 없습니다": "No group in the selection", "지금 칸에 그룹이 없습니다 - 데이터 ▾ 그룹 › 로 먼저 묶으세요": "No group at this cell - group first from Data ▾ Group ›", "이 탭에 그룹이 없습니다": "This sheet has no groups",
    "탭 색…": "Tab color…", "탭 색": "Tab color", "숨기기 취소": "Unhide", "숨긴 시트": "Hidden sheets", "색 없음": "No color",
    "행·열 머리글 표시(엑셀)": "Show row/column headings (Excel)", "탭 색 - #RRGGBB (비우면 지움)": "Tab color - #RRGGBB (empty removes it)",
    // ---- 시트 조건부 서식 확장(feat/sheet-xlsx-2)
    "조건부 서식": "Conditional formatting", "새 규칙…": "New rule…", "규칙 관리…": "Manage rules…", "조건부 서식 지우기(고른 범위)": "Clear conditional formatting (selection)",
    "새 조건부 서식 규칙": "New formatting rule", "조건부 서식 규칙 고치기": "Edit formatting rule", "조건부 서식 규칙 관리": "Conditional formatting rules manager", "적용 범위": "Applies to",
    "보다 큼": "Greater than", "이상": "Greater than or equal", "보다 작음": "Less than", "이하": "Less than or equal", "같음": "Equal to", "같지 않음": "Not equal to",
    "사이(값1~값2)": "Between (value 1 ~ value 2)", "글 포함": "Text that contains", "빈 칸": "Blanks", "빈 칸 아님": "No blanks", "오류 아님": "No errors",
    "상위 N": "Top N", "하위 N": "Bottom N", "평균 초과": "Above average", "평균 미만": "Below average", "중복 값": "Duplicate values", "고유 값": "Unique values",
    "수식(참이면 서식)": "Formula (format when TRUE)", "색조(작은 값 → 큰 값)": "Color scale (low → high)", "데이터 막대": "Data bar", "아이콘 집합": "Icon set",
    "빨강 채움": "Light red fill", "초록 채움": "Green fill", "노랑 채움": "Yellow fill", "굵은 빨강 글자": "Bold red text", "파랑 채움": "Blue fill",
    "포함": "contains", "포함 안 함": "does not contain", "어제": "Yesterday", "내일": "Tomorrow", "지난 7일": "In the last 7 days",
    "이번 주": "This week", "지난주": "Last week", "다음 주": "Next week", "이번 달": "This month", "지난달": "Last month", "다음 달": "Next month",
    "3방향 화살표": "3 arrows", "3방향 화살표(회색)": "3 arrows (gray)", "3 삼각형": "3 triangles", "3 신호등": "3 traffic lights", "3 표지": "3 signs", "3 기호": "3 symbols", "3 깃발": "3 flags", "3 별": "3 stars",
    "4방향 화살표": "4 arrows", "빨강 → 검정": "Red to black", "4 등급": "4 ratings", "4 신호등": "4 traffic lights", "5방향 화살표": "5 arrows", "5 등급": "5 ratings", "5 사분원": "5 quarters", "5 상자": "5 boxes",
    "미리 정한 서식": "Preset", "밑줄": "Underline", "취소선": "Strikethrough",
    "색조": "Color scale", "2색": "2-color", "3색": "3-color", "최소": "Minimum", "중간(50%)": "Midpoint (50%)", "최대": "Maximum", "막대 색": "Bar color", "단색 채우기(끄면 그라데이션)": "Solid fill (off = gradient)",
    "최소 · 최대 = 자동(0 과 값 범위) · 음수는 빨강으로 0 축 왼쪽": "Minimum · maximum = automatic (0 and the value range) · negatives in red left of the 0 axis",
    "아이콘 순서 거꾸로": "Reverse icon order", "아이콘만 표시": "Show icon only", "True 일 경우 중지(아래 규칙은 이 칸에 적용하지 않음)": "Stop if true (rules below do not apply to this cell)",
    "‹ 규칙 관리": "‹ Rules manager", "평균과 같음 포함": "Include equal to average", "개수": "Count", "값1": "Value 1", "값2": "Value 2", "보기": "Show",
    "이 탭 전체": "This sheet", "규칙이 없습니다": "No rules", "위로(우선순위 올림)": "Move up (raise priority)", "아래로": "Move down", "True 일 경우 중지": "Stop if true",
    "위에 있는 규칙이 먼저입니다(엑셀 우선순위) - 같은 서식 속성은 위 규칙이 이기고, 겹치지 않는 속성은 합쳐집니다": "Rules higher in the list come first (Excel priority) - for the same format property the upper rule wins; other properties combine",
    "참 · 거짓을 내는 수식 - 적용 범위 왼쪽 위 칸 기준(예: =$B2>100 · =MOD(ROW(),2)=0) - 칸마다 상대 참조를 옮겨 계산": "A TRUE/FALSE formula relative to the top-left cell of the range (e.g. =$B2>100 · =MOD(ROW(),2)=0) - relative references move per cell",
    "적용 범위를 A1:B9 꼴로 적으세요": "Enter the range like A1:B9", "값2를 적으세요": "Enter value 2", "수식을 읽을 수 없습니다": "Cannot read the formula",
    "조건부 서식 규칙을 고쳤습니다": "Formatting rule updated", "고른 범위에 조건부 서식이 없습니다": "No conditional formatting in the selection",
    // ---- 시트 여러 기준 정렬(feat/sheet-xlsx-2)
    "사용자 지정 정렬…": "Custom sort…", "정렬…": "Sort…", "+ 기준 추가": "+ Add level", "내 데이터에 머리글 표시": "My data has headers", "대/소문자 구분": "Case sensitive",
    "정렬 기준": "Sort by", "다음 기준": "Then by", "셀 값": "Cell values", "셀 색": "Cell color", "글꼴 색": "Font color", "위에 표시": "On top", "아래쪽에 표시": "On bottom",
    "오름차순": "Ascending", "내림차순": "Descending", "이 열에 색이 없습니다": "No colors in this column", "기준 삭제": "Delete level", "정렬 기준을 고르세요": "Choose a sort level",
    "위 기준이 먼저 - 값이 같으면 다음 기준으로 · 빈 칸은 늘 맨 뒤 · 수식의 상대 참조는 줄과 함께 옮긴다": "Upper levels first - ties go to the next level · blanks always last · relative references move with the rows",
    // ---- 시트 표(ListObject) 만들기 · 스타일(feat/sheet-xlsx-2)
    "표로 만들기…": "Format as table…", "표 스타일": "Table style", "요약 행 켜기": "Turn on total row", "요약 행 끄기": "Turn off total row", "범위로 변환": "Convert to range",
    "표 만들기": "Create table", "표에 사용할 데이터": "Data for the table", "머리글 포함": "My table has headers", "요약": "Total",
    "밝게 1": "Light 1", "밝게 9": "Light 9", "밝게 15": "Light 15", "보통 2": "Medium 2", "보통 3": "Medium 3", "보통 4": "Medium 4", "보통 7": "Medium 7", "보통 9": "Medium 9", "어둡게 1": "Dark 1", "어둡게 2": "Dark 2",
    "머리글에 필터 단추 · 줄무늬 · 아래 줄에 넣으면 표가 넓어집니다 · 수식에서 표1[열] 로 부를 수 있습니다": "Filter buttons on the header · banded rows · typing right below grows the table · refer to it in formulas as Table1[Column]",
    "이미 표 안입니다 - 데이터 ▾ 표 › 에서 스타일 · 요약 행 · 범위로 변환": "Already inside a table - use Data ▾ Table › for style · total row · convert to range",
    "범위를 A1:D9 꼴로 적으세요": "Enter the range like A1:D9", "머리글 아래에 데이터 줄이 하나는 있어야 합니다": "At least one data row is needed below the header",
    "지금 칸이 표 안이 아닙니다 - 표 안의 칸을 고른 뒤 쓰세요": "The current cell is not in a table - select a cell inside a table first",
    "표 바로 아래 줄이 비어 있어야 요약 행을 넣을 수 있습니다": "The row right below the table must be empty to add a total row",
    "요약 행을 뺐습니다": "Total row removed", "요약 행을 넣었습니다 - 끝 열 = SUBTOTAL(109, …)": "Total row added - last column = SUBTOTAL(109, …)", "표 스타일을 바꿨습니다": "Table style changed",
    // ---- 시트 CSV · TSV(feat/sheet-xlsx-2)
    "CSV 내보내기 - 지금 탭": "Export CSV - this sheet", "보이는 값 (.csv)": "Displayed values (.csv)", "원 값 (.csv)": "Raw values (.csv)", "보이는 값 - 세미콜론 (.csv)": "Displayed values - semicolon (.csv)",
    "보이는 값 - 탭 (.tsv)": "Displayed values - tab (.tsv)", "가져오기": "Import", "CSV · TSV 파일을 새 탭으로…": "CSV · TSV file as a new sheet…", "30MB 보다 큰 파일은 가져오지 않습니다": "Files larger than 30MB are not imported",
    "그 사이 문서가 밖에서 바뀌어 그만두었습니다 - 다시 해 주세요": "The document changed outside meanwhile - try again",
    // ---- 시트 선택하여 붙여넣기 연산 · 이동 옵션(feat/sheet-xlsx-2)
    "연산 - 더하기": "Operation - add", "연산 - 빼기": "Operation - subtract", "연산 - 곱하기": "Operation - multiply", "연산 - 나누기": "Operation - divide",
    "이 화면에서 복사한 범위만 연산으로 붙일 수 있습니다": "Only a range copied in this editor can be pasted with an operation",
    "이동 옵션…": "Go To Special…", "빈 셀": "Blanks", "수식": "Formulas", "상수": "Constants", "숫자": "Numbers", "텍스트": "Text", "논리값": "Logicals",
    "찾은 칸에 테두리를 두르고 첫 칸을 고릅니다 - 막대의 ◀ ▶ 로 차례로 옮겨 갑니다": "Found cells are outlined and the first is selected - step through them with ◀ ▶ on the bar",
    "해당하는 칸이 없습니다": "No cells were found", "사용한 범위 전체": "Used range", "닫기(표시 지우기)": "Close (clear marks)",
    "내어쓰기 - 들여쓰기 한 단계 줄임": "Decrease indent", "들여쓰기 - 한 단계 늘림(셀 서식에서 회전 · 세로 쌓기 · 셀에 맞춤)": "Increase indent (rotation · stacked · shrink to fit in Format cells)",
  });
  en.patterns.push(
    [/^(.+) - Ctrl\+클릭 = 링크로 이동$/, "$1 - Ctrl+click = follow the link", "whole"],
    [/^(.+) 숨기기 취소$/, "Unhide $1", "whole"],
    [/^데이터 유효성 검사 - (.+)$/, "Data validation - $1", "whole"],
    [/^페이지 설정 - (.+)$/, "Page setup - $1", "whole"],
    [/^시트 보호 - (.+)$/, "Protect sheet - $1", "whole"],
    [/^수준 (\d)$/, "Level $1"],
    [/^그룹 수준 (\d)$/, "Group level $1"],
    [/^"(.+)" 을 보호했습니다 - 잠긴 칸은 고칠 수 없습니다$/, "Protected \"$1\" - locked cells cannot be edited", "whole"],
    [/^"(.+)" 의 보호를 풀었습니다$/, "Unprotected \"$1\"", "whole"],
    [/^용지 (\d+)$/, "Paper $1"],
    [/^(\S+) 에 데이터 유효성을 걸었습니다$/, "Data validation set on $1", "whole"],
    [/^유효성 규칙 (\d+)개를 지웠습니다$/, "Cleared $1 validation rule(s)"],
    [/^(새 조건부 서식 규칙|조건부 서식 규칙 고치기|조건부 서식 규칙 관리) - (.+)$/, (m, a, b) => `${t(a)} - ${b}`, "whole"],
    [/^(.+) 에 조건부 서식을 걸었습니다$/, "Applied conditional formatting to $1", "whole"], [/^조건부 서식 (\d+)개를 지웠습니다$/, "Cleared $1 conditional formatting rule(s)", "whole"],
    [/^고른 범위\((.+)\)$/, "Selection ($1)", "whole"], [/^이동 옵션 - (.+)$/, (m, a) => `Go To Special - ${t(a)}`, "whole"],
    [/^붙일 자리의 값 (.) 복사한 값\(서식은 그대로 · 수식 칸은 =\(수식\)(.)값 · 글 칸과 원본의 빈 칸은 그대로\)$/, "Destination value $1 copied value (formats kept · formula cells become =(formula)$2value · text cells and blank sources unchanged)", "whole"], [/^CSV 를 읽지 못했습니다: (.+)$/, "Could not read the CSV: $1", "whole"],
    [/^(.+) 를 새 탭으로 가져왔습니다 - 칸 (\d+)개 · (\S+) · (\S+)([\s\S]*)$/, (m, f, n, d, e, w) => `Imported ${f} as a new sheet - ${n} cells · ${{ "쉼표": "comma", "탭": "tab", "세미콜론": "semicolon", "세로줄": "pipe" }[d] || d} · ${e}${w}`, "whole"], [/^(\S+) 를 표 (\S+) 로 만들었습니다$/, "Made $1 into table $2", "whole"], [/^표 (\S+) 를 범위로 바꿨습니다$/, "Converted table $1 to a range", "whole"],
    [/^(\S+) 와 겹칩니다$/, "Overlaps $1", "whole"], [/^표를 부르는 수식 (\d+)개는 바꾸지 못했습니다\(#Headers · #Totals 같은 특수 지정\)$/, "$1 formula(s) referring to the table could not be converted (#Headers · #Totals)", "whole"], [/^정렬 - ([A-Z]+\d+(?::[A-Z]+\d+)?)$/, "Sort - $1", "whole"],
    [/^(\S+) 를 기준 (\d+)개로 정렬했습니다( \(첫 줄은 머리글\))?$/, (m, a, n, h) => `Sorted ${a} by ${n} level(s)${h ? " (first row is the header)" : ""}`, "whole"], [/^백분율 기준 - 낮은 값부터 (.+)% 에서 다음 아이콘$/, "Percent thresholds - next icon at $1% from the lowest value", "whole"],
    [/^이 칸에는 (.+)만 넣을 수 있습니다$/, "This cell only accepts $1", "whole"],
    [/^([\s\S]+)\n\n계속할까요\?$/, (m, a) => `${t(a)}\n\nContinue?`, "whole"],
  );
  // ---- 0.26.60 엑셀 가져오기 한도(5000행·200열) 옵션 - 새 문서 창(nexa-newdoc.js) · 시트 '자세히'(sheetnew.js) · 시작 페이지(home.html) · 열린 시트의 띠(sheet.js #importNotice)
  Object.assign(en.dict, {
    "큰 파일도 전부 가져오기": "Import large files in full",
    "가져온 뒤 문서가 바뀌었습니다. 다시 가져오면 그 뒤에 고친 내용은 사라집니다(이전 판은 기록에 남습니다). 계속할까요?": "The document has changed since the import. Re-importing discards the changes made since then (the previous version stays in the history). Continue?",
    "다시 가져오기": "Re-import",
    "5,000행 · 200열을 넘는 칸까지 읽습니다. 가져오기와 편집이 느려질 수 있습니다": "Also reads cells beyond 5,000 rows · 200 columns. Importing and editing may be slower",
    "5,000행 · 200열을 넘는 칸까지 같은 문서로 다시 가져옵니다(가져온 뒤 고치지 않았을 때만)": "Re-imports into the same document including cells beyond 5,000 rows · 200 columns (only if it has not been edited since the import)",
    "다시 가져오는 중… 큰 파일은 몇 분 걸릴 수 있습니다": "Re-importing… large files can take a few minutes",
    "큰 파일이라 5,000행 · 200열까지만 가져왔습니다": "This file is large - only 5,000 rows · 200 columns were imported",
    "엑셀에서 가져올 때 5,000행 · 200열 한도로 잘린 시트를, 고치기 전에 다시 가져올 수 있습니다": "A sheet cut at the 5,000-row · 200-column import limit can be re-imported before it is edited",
    "고친 것이 있어 다시 가져오지 않습니다 - 고친 것을 잃지 않도록(새 문서 창에서 '큰 파일도 전부 가져오기'를 켜고 새로 가져오세요)": "Not re-importing because there are edits - so they are not lost (turn on 'Import large files in full' in the New deck dialog and import again)",
  });
  en.patterns.push(
    [/^칸 ([\d,]+)개 · ([\d,]+)행 × ([\d,]+)열 - 큰 문서라 느릴 수 있습니다$/, "$1 cells · $2 rows × $3 columns - large document, may be slow", "whole"],
    [/^다시 가져오지 못했습니다: ([\s\S]+)$/, "Could not re-import: $1", "whole"],
  );
  // ---- 0.26.61 개체 링크(세 편집기 공용 칸 nexa-shape.js linkRow · bindLink · 기능 찾기 objLink · 페이지 · 시트 속성 칸)
  Object.assign(en.dict, {
    "누르면 이동하는 주소 - 편집 중에는 Ctrl+클릭 또는 [열기]로 엽니다": "Address to go to when clicked - while editing, open with Ctrl+click or [Open]",
    "http(s):// · mailto: 로 시작하는 주소나 #대상만 걸 수 있습니다": "Only addresses starting with http(s):// · mailto: or a #target can be linked",
    "시트 연결(표 · 차트 값) - 링크가 아닙니다": "Sheet connection (table · chart values) - not a link",
    "https://… · mailto:… · #대상": "https://… · mailto:… · #target",
    "링크 열기 - Ctrl+클릭과 같다": "Open link - same as Ctrl+click",
    "링크가 없습니다": "No link",
    "개체 링크…": "Object link…",
    "링크를 걸 개체(그림 · 도형 · 글 상자 - 잠기지 않은 것)를 고른 뒤 쓸 수 있습니다": "Select an object to link (image · shape · text box - not locked) first",
    "https://… · #책갈피 · #제목 문단 id": "https://… · #bookmark · #heading paragraph id",
    "누르면 이동하는 주소 또는 문서 안 대상(#책갈피 이름 · #제목 문단 id) - 편집 중에는 Ctrl+클릭 또는 [열기] · DOCX 도 같은 링크": "Address or in-document target to go to when clicked (#bookmark name · #heading paragraph id) - while editing, Ctrl+click or [Open] · same link in DOCX",
    "https://… · #탭!A1 · #A1": "https://… · #Tab!A1 · #A1",
    "누르면 이동하는 주소 또는 문서 안 칸(#탭!A1 · #A1 · #이름 - 칸 링크와 같은 표기) - 편집 중에는 Ctrl+클릭 또는 [열기] · XLSX 도 같은 링크": "Address or in-document cell to go to when clicked (#Tab!A1 · #A1 · #name - same notation as cell links) - while editing, Ctrl+click or [Open] · same link in XLSX",
  });
  en.patterns.push(
    [/^Ctrl\+클릭 = (?!슬라이드 )(.+) 로 이동$/, "Ctrl+click = go to $1"],  // 개체 링크 풍선말(페이지 #책갈피 · 시트 #탭!A1) - whole 이 아니다(whole 은 조각 번역 · 일반 패턴보다 먼저라 위 슬라이드 전용 '슬라이드 … 로 이동' 을 가렸다) · '열기' 는 위의 기존 패턴
    [/^열 수 없는 링크: (.+)$/, "Cannot open link: $1", "whole"],
    [/^그런 슬라이드가 없습니다: (.+)$/, "No such slide: $1", "whole"],
    [/^그런 탭 · 칸이 없습니다: (.+)$/, "No such tab or cell: $1", "whole"],
  );
  // ---- 0.26.62 선 모양 · 화살촉(세 편집기 공용 칸 nexa-shape.js dashRow · arrowRow · 기능 찾기 lineDash · arrowHeads - 단추 풍선말은 '시작 화살촉 · 삼각형' 처럼 조각 번역)
  Object.assign(en.dict, {
    "화살촉": "Arrowheads",
    "선 모양…": "Line style…",
    "화살촉…": "Arrowheads…",
    "선이나 도형(잠기지 않은 것)을 고른 뒤 쓸 수 있습니다": "Select a line or shape (not locked) first",
    "선이나 화살표(잠기지 않은 것)를 고른 뒤 쓸 수 있습니다": "Select a line or arrow (not locked) first",
  });
  // ---- 0.26.63 그림 톤 · 효과(세 편집기 공용 칸 nexa-shape.js toneRow · effectRow · 기능 찾기 picTone · objEffect) - 변수 든 문구가 없어 패턴은 넣지 않는다
  Object.assign(en.dict, {
    "그림 톤": "Picture tone",
    "그림 톤…": "Picture tone…",
    "효과…": "Effects…",
    "그림(잠기지 않은 것)을 고른 뒤 쓸 수 있습니다": "Select a picture (not locked) first",
    "그림이나 도형(잠기지 않은 것)을 고른 뒤 쓸 수 있습니다": "Select a picture or shape (not locked) first",
    "액자 색": "Frame color",
    "액자 굵기(pt)": "Frame width (pt)",
    "액자 색 고르기": "Choose frame color",
    "빛 색 고르기": "Choose glow color",
    "원 모양": "Circle",  // 효과 단추 풍선말(사전의 '원' 은 도형 이름 Ellipse)
    "액자 두께(pt) - 비우면 수준(약 2.25 · 중 4.5 · 강 7.5)": "Frame width (pt) - empty = by level (low 2.25 · medium 4.5 · high 7.5)",
  });
  // ---- PG-232 가져오기 한도 밖 칸을 참조하는 수식 칸의 풍선말(sheet.js FAR_TIP)
  Object.assign(en.dict, { "한도 밖 칸을 참조 - 가져온 값 표시 중 · 제한 없이 다시 가져오면 풀림": "Refers to cells beyond the import limit - showing the imported value · re-import without the limit to recalculate" });
  // ---- 0.26.65 개체 오른쪽 메뉴 링크 항목(nexa-shape.js linkItems - 링크… 와 링크 지우기 는 위 사전에 있다)
  Object.assign(en.dict, { "링크 열기": "Open link" });
  // ---- 0.26.65 그림 테두리 선 모양(공용 dashRow 의 묶음 이름 - 단추 풍선말은 0.26.62 선 모양 이름 그대로)
  Object.assign(en.dict, { "테두리 모양": "Border style" });
  // ---- 0.26.65 내보내기 알림 - 흐림 톤 그림(DOCX · XLSX 에 톤 없이 · shape_style.export_notes → 응답 warnings → nexa-export.js 가 끝 알림 뒤에 ' - ' 로)
  en.patterns.push([/^내보냈습니다: (.+) - 흐림 톤 그림 (\d+)개는 톤 없이 내보냈습니다$/, "Exported: $1 - $2 picture(s) with the blur tone were exported without the tone", "whole"]);  // 파일 이름(사용자 글)이 든 끝 알림 - 조각 번역보다 먼저
  en.patterns.push([/^흐림 톤 그림 (\d+)개는 톤 없이 내보냈습니다$/, "$1 picture(s) with the blur tone were exported without the tone"]);
  // ---- 요청 단계 줄(nexa-reqstage.js) - 접수 → 전달 → 착수 → 완료 · 경과. 경과가 든 패턴은 앞 낱말(또는 +)을 못박아 화면의 다른 "3분" 을 건드리지 않는다
  Object.assign(en.dict, {
    "접수": "Received", "전달": "Delivered", "전달 대기": "Waiting for delivery", "착수": "Started", "아직 보내지 않음": "not sent yet", "연결되면 전달됩니다": "delivered once connected",
    "답을 기다리는 중": "Waiting for your answer", "앞 요청 처리 중": "Working on an earlier request", "이 세션이 처리하고 있는 요청 수": "Requests this session is working on",
    "엔진 반영 대기": "Waiting for the engine change", "세션 작업 중": "session is working",
  });
  {
    const DU = "\\d+(?:초|분|시간|일)(?: \\d+(?:초|분|시간))?", UN = { 초: "s", 분: "m", 시간: "h", 일: "d" };
    const du = (s) => s.replace(/(\d+)(초|분|시간|일)/g, (m, n, u) => n + UN[u]);
    en.patterns.push(
      [new RegExp(`^\\+(${DU})$`), (m, a) => `+${du(a)}`],
      [new RegExp(`^(처리 중|전달 대기|승인 대기|대기) (${DU})$`), (m, a, b) => `${t(a)} ${du(b)}`],
      [/^서버 작업 #(\d+)$/, "Server work #$1"],
      [/^처리 중 (\d+)건$/, "Working on $1"],  // 시작 페이지 수동 세션 줄
      [new RegExp(`^전달됨 · (.+)[이가] 읽는 중(?: (${DU}))?$`), (m, a, b) => `Delivered · ${a === "세션" ? "session" : t(a)} is reading${b ? ` ${du(b)}` : ""}`, "whole"],  // 가운데는 세션 이름(사용자 글)
      [new RegExp(`^마지막 신호 (${DU}) 전$`), (m, a) => `Last signal ${du(a)} ago`],
      [new RegExp(`^접수 → (완료|거절) (${DU})$`), (m, a, b) => `Received → ${t(a)} ${du(b)}`],
      [/^(접수|전달|착수|완료|거절) (\d{4}-\d\d-\d\d \d\d:\d\d(?::\d\d)?)$/, (m, a, b) => `${t(a)} ${b}`],
    );
  }
  // ---- 0.26.71 영어 화면에 남던 UI 문구(i18n_scan) - 사전에 없던 글 · 변하는 부분이 든 글. 패턴은 낱말을 못박아 다른 문구의 번역을 가리지 않는다
  Object.assign(en.dict, {
    "커밋": "Commit",  // 엔진 세션 시작 창의 할 수 있는 것(agents ENGINE_PROFILE_INFO caps) · 배포 계획 머리
    "적용 글꼴 · 본문 ·": "Applied font · Body ·", "적용 글꼴 · 제목 ·": "Applied font · Title ·", "적용 글꼴 · 코드 ·": "Applied font · Code ·",  // 속성 패널 적용 글꼴 줄(studio.js ROLE)
    "시트 문서의 템플릿입니다 - 색·셀 스타일·글꼴과 표지·이력·개요·요약·상세목록 페이지. 새 시트를 만들 때 고릅니다.": "Templates for sheet documents - colors, cell styles and fonts plus cover, history, outline, summary and detail-list pages. Pick one when creating a new sheet.",
    "테마의 색·셀 스타일과 표지·이력·개요·요약·상세목록 페이지로 첫 시트를 만듭니다. 다른 작업 공간의 회사 테마(로고 포함)는 새 작업 공간으로 복사합니다.": "Creates the first sheet with the theme's colors and cell styles and its cover, history, outline, summary and detail-list pages. A company theme (logo included) from another workspace is copied into the new workspace.",
  });
  {
    // 변경 탭 최근 수정 대상 풍선말 '제목 - 종류·종류'(studio.js recentRow · deckdiff kinds · extra) - 제목은 사용자 글이라 그대로('(레이아웃)' 꼴만 번역)
    const CK = "위치·크기|글자|그림|모양|추가|삭제|이동|요소 순서|노트|레이아웃|바탕|부|댓글(?:\\([^()]*\\))?";
    const CKX = { "요소 순서": "Element order", "레이아웃": "Layout", "부": "Part" };
    const ck = (k) => { const c = /^댓글\((.+)\)$/.exec(k); return c ? `${t("댓글")} (${c[1].split(" · ").map((x) => t(x)).join(" · ")})` : CKX[k] || t(k); };
    en.patterns.push(
      [/^(왼쪽 맞춤|가로 가운데 맞춤|오른쪽 맞춤|위쪽 맞춤|세로 가운데 맞춤|아래쪽 맞춤|가로 간격 같게|세로 간격 같게) - (맞출 개체를 고른 뒤 쓸 수 있습니다|둘 이상 고른 뒤 쓸 수 있습니다|셋 이상 고른 뒤 쓸 수 있습니다)$/, (m, a, b) => `${t(a)} - ${t(b)}`],  // 맞춤 단추 풍선말(nexa-shape.js alignRow · 이름 - 까닭)
      [new RegExp(`^(.+) - ((?:${CK})(?:·(?:${CK}))*)$`), (m, a, b) => `${/^\([^()]+\)$/.test(a) ? t(a) : a} - ${b.match(new RegExp(`${CK}`, "g")).map(ck).join(" · ")}`, "whole"],
      [/^(.+) - 누르면 새 탭에서 열립니다\(Shift\+누름 = 이 탭에서\)$/, "$1 - click to open in a new tab (Shift+click = this tab)", "whole"],  // 시작 페이지 작업 공간 행(home.html - 앞은 경로)
      [/^\(기본:? ([A-Za-z0-9][\w.\-/[\]]*)\)$/, "(default $1)"],  // 세션 시작 창 모델 칸(home.html · wsession.js - 모델 이름은 그대로)
      [/^기본 모델 출처: (기본|전역|작업 공간)$/, (m, a) => `Default model source: ${["default", "global", "workspace"][["기본", "전역", "작업 공간"].indexOf(a)]}`],  // agents.effective sources.model(사전 꼴 '키: 값' 을 쓰면 i18n_check 중복 키로 잡힌다)
      [/^(글자|칩|상자|원|그림|선|화살표|표|실행계획 표|코드|실행계획|글머리|곡선|도형|묶음|차트|아이콘|표 객체) ([A-Za-z][\w-]*)$/, (m, a, b) => `${t(a)} ${b}`],  // 오른쪽 클릭 메뉴 제목 '종류 id'(studio.js TYPE_KO)
      [/^요소 (\d+)개$/, "$1 elements"],  // 여럿 고른 오른쪽 클릭 메뉴 제목
    );
  }
})();
