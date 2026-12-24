// nexa-shape.js - 도형의 "모양" 속성 칸(채움 · 선 · 회전 · 모서리 · 그림자) - 페이지 도형과 시트 도형이 같은 칸 순서 · 같은 이름 · 같은 컨트롤 · 같은 규칙을 쓴다(한 기준).
//   화면마다 다른 것(자리·크기 칸 · 순서 · 글 · 저장하는 법)은 부르는 쪽이 앞뒤에 붙이고, 여기는 어댑터만 받는다.
//
//   NexaShape.rows(o, opt)            → 속성 칸 HTML(label + 컨트롤 쌍들 - 부르는 쪽의 .pp 안에 넣는다)
//       o   = 도형 { shape, w, h, fill, line{c,w,dash} | null, rot, radius, shadow } 또는 그림 { border{c,w,dash}? }(opt.kind "image")
//       opt = { unit: "mm" | "px"(모서리 단위 - 표기 · 기본값) · tokens: [[값, 이름]…](선 색에 더할 테마 색 - 없으면 #색만) · kind: "image" 면 그림 칸(테두리) }
//   NexaShape.apply(o, key, value)    → 고친 새 도형(순수 함수). key = fill · falpha · ftype · g1 · g2 · gangle · lc · lalpha · dash · lw · rot · radius · shadow
//       그림자 값 key = shblur · shdx · shdy(px) · shc(색 #RRGGBB · "" = 검정 기본) · shalpha(투명도 % - 0 = 불투명) - 그림자가 켜져 있을 때만(도형 · 그림 같다)
//       그림자 shadow = true(기본값: 흐림 6 · 가로 2 · 세로 3 · #000000 · 불투명도 0.3) 또는 { blur, dx, dy, color, alpha }(바꾼 키만 적는다 - 빠진 키는 기본값 ·
//       모두 기본값으로 돌아가면 true) - 세 화면 같은 표기(슬라이드 render.js · page-render.js shadowCss · shape_style.py check_shadow · shadow_xml)
//       화살 머리 key = head(none | start | end | both - 화살표(shape arrow)만 · end = 키 삭제(키 없음 = end) · 모르는 값 · 선 · 다른 도형 · 그림은 그대로) - 슬라이드 화살표와 같은 표기
//         (render.js lineSvg · page-render.js objectSvg · shape_style.check_head) · 칸 이름 head(선 칸 뒤 · 화살표일 때만 - 슬라이드는 자체 머리 칸이라 no 로 뺀다 · 메뉴에는 없다)
//       그림 테두리 key = bdash · bc · bw · balpha(도형의 dash · lc · lw · lalpha 와 같은 규칙 - 페이지 그림 개체 · 시트 그림 · bdash 값 = none | DASH_PAT 9가지 - 0.26.65)
//       효과 key = effect(그림 "" 없음 | round | circle | softEdge | frame | glow · 닫힌 도형 "" | glow | softEdge - 0.26.63 · 없음이면 효과 필드 모두 삭제 · circle 은 effectLevel 삭제) ·
//         effectLevel(1 · 2 · 3 - 원 밖) · effectColor(빛 색 #RRGGBB · "" = 기본) · frameColor(액자 색) · frameWidth(액자 굵기 pt → 저장 px)
//         - 슬라이드와 같은 표기 · 같은 값(render.js effectCss · page-render.js effectCss · shapeFx · shape_style.py) · 칸 이름 effect(그림 = 그림자 칸 뒤 · 도형 = 그림자 칸 뒤 · 공용 effectRow)
//       그림 톤 key = tone("" 원본 | gray | blur | dim | sepia - 0.26.63 · 그림만 · 칸 이름 tone · 공용 toneRow)
//       그림 자르기 key = crop([왼, 위, 오른, 아래] 비율 배열 - 0~0.95 로 묶음 · 왼+오른 또는 위+아래가 0.95 를 넘으면 받지 않음 · 넷 다 0 · "" · null = 키 삭제)
//         · cropL · cropT · cropR · cropB(한 변씩 - 값 = % 숫자 0~95) - 그림만 · 슬라이드 그림과 같은 표기(render.js elImage · page-render.js cropBox · cropImgCss · shape_style.check_crop)
//         · 칸 이름 crop(효과 칸 뒤 - 슬라이드는 자체 자르기 칸이라 no 로 뺀다)
//       그림 투명도 key = opacity(값 = 투명도 % 숫자 0~100 · 0 = 불투명 - 페이지 그림 개체의 투명도 칸과 같은 뜻 · 모델은 opacity = 1 - %/100(소수 둘째 자리) · 1(0%)이면 키 삭제) - 그림만
//         · 칸 이름 opacity(자르기 칸 뒤 · 기본은 내지 않는다 - opt.opacity true 또는 only 에 적을 때만 · 시트 그림이 켠다 - 페이지는 자체 칸 · 슬라이드도 자체 칸)
//       그림 대체 텍스트 key = alt(글 · 앞뒤 공백 제거 · 비면 키 삭제) - 그림만
//         · 칸 이름 alt(맨 끝 · 글 입력 하나 - 기본은 내지 않는다 - opt.alt true 또는 only 에 적을 때만 · 페이지 그림 개체가 켠다 - 시트는 자체 칸)
//       그림 테두리 border = 도형 line 과 같은 구조 { c, w(pt · 늘 적는다), dash } - 단 필드가 없으면 테두리 없음(도형 line 은 없으면 기본 실선 - 반대)
//       채움 = 색(글) 또는 그라데이션 { gradient: { angle, stops: [색, 색, …] | [[위치, 색], …] } }(세 화면 같은 표기 - 슬라이드 fill · shape_style.py)
//       ftype "grad" = 지금 색에서 시작하는 두 색 그라데이션으로 · g1/g2 = 시작/끝 색 · gangle = 방향(도 · 0 = 왼→오 · 90 = 위→아래) · 색을 고르면(fill) 단색으로 돌아간다
//   NexaShape.sizeRows(o, opt) · bindSize(host) → 속성 패널의 크기 묶음(가로 🔗 세로 · 그림은 배율 · 원본 크기 · 원래 크기 - 세 편집기 같은 꼴 · 0.26.56)
//   NexaShape.orderRow(opt) · orderCan(on) · orderIcon(how) → 배치 순서 그림 단추 4개(맨 앞 · 앞 · 뒤 · 맨 뒤 - 메뉴 orderItems 와 같은 그림 · 문구 · 단축키)
//   NexaShape.alignRow(opt) · alignMenu(opt) · alignCommands(opt) · alignIcon(how) · alignTo(ed) → 맞춤 6 + 간격 같게 2(속성 패널 · 메뉴 '맞춤 ›' · 기능 찾기 - 0.26.57 · 계산은 NexaObjects.alignPlan)
//   NexaShape.lockBtn(on, opt) · lockPanel(host, on) · lockItem · lockExtra · lockCommand → 개체 잠금(locked: true - 패널 머리 자물쇠 · 칸 끄기 · 메뉴 '잠금 / 잠금 풀기' · 기능 찾기 - 0.26.58)
//   NexaShape.rotRow(o, opt) · flipIcon(k) · flipItems(f) · flipCommands(opt) · rotItems(now, abs, rel, flip) → 회전 · 뒤집기 한 줄(회전(°) + 좌우 ⇋ · 상하 ⇅ 단추 · 메뉴 회전 묶음 · 기능 찾기 - 0.26.59 · 필드 flipH · flipV = 슬라이드와 같다)
//   NexaShape.linkRow(o, opt) · bindLink(host, a) · linkSafe(v) · setLink(o, v) · linkOpen(v, go) · linkClick(layer, a) · linkCommand(opt) → 개체 링크(필드 link - 주소 · #문서 안 · 거르기 · Ctrl+클릭 · 기능 찾기 objLink - 0.26.61) · linkItems(l, locked) = 개체 메뉴 링크 항목(menu 의 a.link - 0.26.65)
//   NexaShape.dashRow(o, opt) · arrowRow(o, opt) · arrowOf(o, end) · swapEnds(o) · lineFocus(host, which) · lineCommands(opt) → 선 모양 9가지 · 화살촉(시작 · 끝 종류 6 · 크기 3) 그림 단추(0.26.62 -
//       apply key dash = DASH_PAT 이름 · key "arrowStart.type" | "arrowStart.size" | "arrowEnd.type" | "arrowEnd.size" = setArrow · 필드 arrowStart · arrowEnd {type, size} = 슬라이드와 같다 · 기능 찾기 lineDash · arrowHeads)
//   NexaShape.lwPt(px) · lwPx(pt, old) → 선 굵기 px ↔ pt(슬라이드 저장 px · 패널 pt - 같은 pt 를 다시 고르면 old 그대로) · seriesRow · seriesColors → 차트 '계열 색' 칸 · colors 배열(0.26.58)
//   NexaShape.menu(o, a)              → 개체 오른쪽 메뉴의 항목(두 화면 같은 순서 - 아래 menu 주석 · a.lock() = 잠금 토글 항목 · a.locked = 잠김)
//   NexaShape.bind(host, a)           → host 안의 칸을 연결. a = { target(el) → 도형 id | null · get(id) → 도형 · set(id, fn) 저장(fn(도형) → 새 도형) · color(c) → CSS 색 · groups(key) → 색 창의 테마 색 묶음
  //       · 색 칸(채움 fill · 선 색 lc · 테두리 색 bc) 끝 = 분리형 색 단추(왼쪽 [data-ns-last] 마지막 색 바로 · 오른쪽 [data-ns-more] 색 창 + 투명도 줄 - 고른 "#RRGGBBAA" 는 색 → 투명도 칸 순서로 한 번에 저장)
  //       · shapeGroups: 도형 바꾸기(shape 칸 - select) 무리 [[이름…], …] - 없으면 SWAP_GROUPS }
  //   NexaShape.swapShape(o, to, groups) → 도형 종류를 바꾼 새 도형(순수 함수 - 못 바꾸면 o 그대로). groups = 같이 바꿀 수 있는 무리(없으면 SWAP_GROUPS = 선 · 화살표 / 사각형 · 둥근 사각형 · 타원)
  //       · 지금 종류(없으면 rect)와 같은 무리 안의 이름으로만 · 선(LINES)과 선 아닌 것은 무리를 어떻게 넘겨도 서로 바꾸지 않는다(채움 · 회전 · 그림자 · 글 키가 다르다)
  //       · 같은 종류 · 모르는 이름 · 그림(canBorder) → o 그대로 · 바꾼 뒤 새 종류가 못 갖는 키를 지운다: radius(rect · round 만) · head(arrow 만) - page_doc · sheet_doc 검사와 같은 규칙
  //       · apply(o, "shape", 이름) = swapShape(o, 이름)(기본 무리) - apply 의 인자는 그대로 두고 무리는 부르는 쪽 자료라 따로 받는다
//
//   규칙(두 화면 공통): 색은 "#RRGGBB" 또는 "#RRGGBBAA"(끝 두 자리 = 불투명도 - 투명도 칸이 고친다) · 색을 바꿔도 투명도는 남는다 · 선 색 기본 = 검정(#333333 - 필드 없음)
//   · 회전 = 도(시계 방향 · 0 이면 필드 삭제) · 모서리 = 짧은 변의 반까지 · 그림자 = true | {blur, dx, dy, color, alpha}(끄면 필드 삭제 · 켜져 있을 때 '있음'을 다시 눌러도 값은 남는다) · 선·화살표에는 채움 · 회전 · 모서리 · 그림자가 없고 선을 없앨 수 없다
//   · 그림 테두리 = 없음이 기본(끄면 필드 삭제) · 색 · 투명도 규칙은 선과 같다 · 굵기 0.25 ~ 20pt · 도형(shape 필드 · type "shape")에는 없다
(function (root) {
  "use strict";
  /** 도형 종류 목록(PG-133 ⑤ - 보이는 이름 · 순서 · 무리를 한 곳에. 값은 각 화면의 모델 값 그대로 · on = 그 종류를 넣을 수 있는 화면).
   *  슬라이드(PG-133 ⑤ 3단계): 기본 다섯(사각형 · 둥근 사각형 · 타원 · 선 · 화살표)은 세 화면 같은 이름 · 차례 - 슬라이드 모델은 요소 type(rect · rect+모서리 r-m · ellipse · line · arrow)으로 넣는다(studio.js addEl).
   *  무리 preset = 슬라이드 전용 PowerPoint 기본 도형 68종(요소 type "shape" 의 shape 값) - 모양은 render.js SHAPES · common.py 가 그리고(페이지 · 시트 렌더는 못 그린다) 이름 · 차례는 여기가 원본
   *  (nexa_shape_check 가 render.js shapeNames 와 값 · 이름 · 차례를 대조한다).
   *  검사 쪽 목록(shape_style.SHAPE_KINDS → page_doc.OBJ_SHAPES · sheet_doc.SHAPES)과 같아야 한다 */
  const P_ = (id, label, cat) => ({ id, label, group: "preset", cat, on: ["slide"] });
  /** 슬라이드 도형(preset) 갈래 - 넣기 패널 · 도형 메뉴가 이 차례 · 이름으로 묶는다(PowerPoint 도형 갈래) */
  const PRESET_CATS = [["basic", "기본 도형"], ["arrow", "블록 화살표"], ["flow", "순서도"], ["callout", "설명선"], ["star", "별 및 현수막"], ["math", "수식 도형"]];
  const KINDS = [
    { id: "rect", label: "사각형", group: "closed", on: ["page", "sheet", "slide"] }, { id: "round", label: "둥근 사각형", group: "closed", on: ["page", "sheet", "slide"] },
    { id: "ellipse", label: "타원", group: "closed", on: ["page", "sheet", "slide"] },
    { id: "line", label: "선", group: "line", on: ["page", "sheet", "slide"] }, { id: "arrow", label: "화살표", group: "line", on: ["page", "sheet", "slide"] },
    { id: "bracket-l", label: "대괄호 [", group: "bracket", on: ["page"] }, { id: "bracket-r", label: "대괄호 ]", group: "bracket", on: ["page"] },
    { id: "brace-l", label: "중괄호 {", group: "bracket", on: ["page"] }, { id: "brace-r", label: "중괄호 }", group: "bracket", on: ["page"] },
    P_("triangle", "삼각형", "basic"), P_("rtTriangle", "직각 삼각형", "basic"), P_("diamond", "마름모", "basic"), P_("parallelogram", "평행사변형", "basic"), P_("trapezoid", "사다리꼴", "basic"),
    P_("pentagon", "오각형", "basic"), P_("hexagon", "육각형", "basic"), P_("octagon", "팔각형", "basic"),
    P_("rightArrow", "오른쪽 화살표", "arrow"), P_("leftArrow", "왼쪽 화살표", "arrow"), P_("upArrow", "위쪽 화살표", "arrow"), P_("downArrow", "아래쪽 화살표", "arrow"), P_("leftRightArrow", "좌우 화살표", "arrow"),
    P_("chevron", "갈매기형 수장", "arrow"), P_("homePlate", "오각 화살표", "arrow"), P_("star5", "별", "star"), P_("plus", "십자형", "basic"),
    P_("callout", "사각형 설명선", "callout"), P_("roundCallout", "모서리가 둥근 설명선", "callout"), P_("can", "원기둥", "basic"), P_("cube", "정육면체", "basic"),
    P_("flowChartProcess", "순서도: 프로세스", "flow"), P_("flowChartDecision", "순서도: 판단", "flow"), P_("flowChartDocument", "순서도: 문서", "flow"), P_("flowChartInputOutput", "순서도: 데이터", "flow"),
    // 프리셋 기하 43종(render.js PRESET_GEOM - 값 = PowerPoint prst 그대로)
    P_("upDownArrow", "상하 화살표", "arrow"), P_("bentArrow", "굽은 화살표", "arrow"), P_("uturnArrow", "U자형 화살표", "arrow"), P_("stripedRightArrow", "줄무늬 오른쪽 화살표", "arrow"),
    P_("notchedRightArrow", "톱니 오른쪽 화살표", "arrow"), P_("rightArrowCallout", "오른쪽 화살표 설명선", "arrow"),
    P_("flowChartTerminator", "순서도: 종료", "flow"), P_("flowChartMultidocument", "순서도: 다중 문서", "flow"), P_("flowChartPredefinedProcess", "순서도: 미리 정의된 처리", "flow"),
    P_("flowChartManualInput", "순서도: 수동 입력", "flow"), P_("flowChartPreparation", "순서도: 준비", "flow"), P_("flowChartConnector", "순서도: 연결자", "flow"),
    P_("flowChartOffpageConnector", "순서도: 페이지 연결자", "flow"), P_("flowChartOnlineStorage", "순서도: 저장 데이터", "flow"), P_("flowChartMagneticDisk", "순서도: 자기 디스크", "flow"),
    P_("flowChartDelay", "순서도: 지연", "flow"), P_("flowChartMerge", "순서도: 병합", "flow"), P_("flowChartCollate", "순서도: 대조", "flow"),
    P_("wedgeEllipseCallout", "타원형 설명선", "callout"), P_("cloudCallout", "구름 모양 설명선", "callout"), P_("borderCallout1", "선 설명선 1", "callout"),
    P_("star4", "별: 꼭짓점 4개", "star"), P_("star6", "별: 꼭짓점 6개", "star"), P_("star8", "별: 꼭짓점 8개", "star"), P_("star16", "별: 꼭짓점 16개", "star"),
    P_("irregularSeal1", "폭발 1", "star"), P_("ribbon2", "리본", "star"), P_("wave", "물결", "star"),
    P_("frame", "액자", "basic"), P_("donut", "도넛", "basic"), P_("noSmoking", "금지", "basic"), P_("heart", "하트", "basic"), P_("lightningBolt", "번개", "basic"), P_("moon", "달", "basic"),
    P_("cloud", "구름", "basic"), P_("arc", "원호", "basic"), P_("pie", "부분 원", "basic"), P_("chord", "현", "basic"),
    P_("mathPlus", "더하기 기호", "math"), P_("mathMinus", "빼기 기호", "math"), P_("mathMultiply", "곱하기 기호", "math"), P_("mathDivide", "나누기 기호", "math"), P_("mathEqual", "등호", "math"),
  ];
  /** 슬라이드 도형 갈래별 목록 [[갈래 이름, [[값, 이름], …]], …](PRESET_CATS 차례 · 갈래 안은 KINDS 차례) */
  const presetCats = () => PRESET_CATS.map(([c, l]) => [l, KINDS.filter((k) => k.group === "preset" && k.cat === c).map((k) => [k.id, k.label])]);
  /** 그 화면("page" | "sheet" | "slide")의 도형 종류 [[값, 이름], …](목록 순서 · group 을 주면 그 무리만) */
  const kindList = (screen, group) => KINDS.filter((k) => k.on.includes(screen) && (!group || k.group === group)).map((k) => [k.id, k.label]);
  /** 그 화면의 도형 바꾸기 무리 [[값, …], …](무리가 처음 나오는 순서 - 닫힌 도형 / 선 / 괄호) */
  function kindGroups(screen) {
    const out = [], at = {};
    for (const k of KINDS) { if (!k.on.includes(screen)) continue; if (!(k.group in at)) { at[k.group] = out.length; out.push([]); } out[at[k.group]].push(k.id); }
    return out;
  }
  const kindName = (id) => (KINDS.find((k) => k.id === id) || {}).label || "";
  const LINES = KINDS.filter((k) => k.group === "line").map((k) => k.id), CLOSED = KINDS.filter((k) => k.group === "closed").map((k) => k.id);
  /** 도형 바꾸기의 기본 무리(시트 도형) - 페이지는 괄호 무리를 더해 넘긴다 */
  const SWAP_GROUPS = [LINES, CLOSED];
  /** 화살 머리 방향(키 없음 = end) - 슬라이드 화살표 head · page-render.js objectSvg · shape_style.ARROW_HEADS 와 같은 값 */
  const HEADS = ["none", "start", "end", "both"];
  /** 선 모양(dash · 0.26.62) - 슬라이드 render.js LINE_DASHES · common.LINE_DASHES 와 같은 이름 · 같은 무늬(굵기 배수). dash · dot 은 옛 값 그대로(PPTX/DOCX/XLSX dash · sysDot) */
  const DASH_PAT = { solid: [], dash: [4, 3], dot: [1, 1], sysDash: [3, 1], sysDot: [1, 1], dashDot: [4, 3, 1, 3], lgDash: [8, 3], lgDashDot: [8, 3, 1, 3], lgDashDotDot: [8, 3, 1, 3, 1, 3] };
  /** 선 모양 고르기 [값, 이름](세 편집기 같은 차례 · 이름 - 슬라이드 LINE_DASH_KO 와 같다 · sysDot 은 dot 과 같은 무늬라 목록에 없다) */
  const DASH_LIST = [["solid", "실선"], ["dash", "파선"], ["dot", "점선"], ["sysDash", "짧은 파선"], ["dashDot", "파선-점선"], ["lgDash", "긴 파선"], ["lgDashDot", "긴 파선-점선"], ["lgDashDotDot", "긴 파선-점선-점선"]];
  /** 화살촉 종류 · 크기(0.26.62 - 슬라이드 arrowStart · arrowEnd {type, size} 와 같은 이름 · 값 · render.js ARROW_TYPES · ARROW_SIZES · common 과 같다) */
  const ARROW_TYPES = ["none", "triangle", "arrow", "stealth", "diamond", "oval"], ARROW_SIZES = { sm: 2, med: 3, lg: 5 };
  const ARROW_LIST = [["none", "없음"], ["triangle", "삼각형"], ["arrow", "열린 화살표"], ["stealth", "스텔스"], ["diamond", "마름모"], ["oval", "원"]], ARROW_SIZE_LIST = [["sm", "작게"], ["med", "보통"], ["lg", "크게"]];
  const HEX = /^#([0-9a-f]{6})([0-9a-f]{2})?$/i;
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const isLine = (o) => LINES.includes(o && o.shape);
  /** "#RRGGBBAA" 의 색 부분(소문자) - 그 밖의 값은 그대로 */
  const base6 = (c) => (/^#[0-9a-f]{8}$/i.test(c || "") ? c.slice(0, 7) : c || "");
  /** 투명도 %(0 = 불투명) - 색의 끝 두 자리에서 */
  const alphaPct = (c) => (/^#[0-9a-f]{8}$/i.test(c || "") ? Math.round((1 - parseInt(c.slice(7), 16) / 255) * 100) : 0);
  /** 투명도 % → 끝 두 자리("" = 불투명) */
  const alphaHex = (pct) => { const a = Math.round((1 - Math.max(0, Math.min(100, +pct || 0)) / 100) * 255); return a >= 255 ? "" : a.toString(16).padStart(2, "0"); };
  const same = (a, b) => String(a || "").toLowerCase() === String(b || "").toLowerCase();
  const lineOf = (o) => (o.line === null ? null : o.line || {});
  /** 그림 테두리를 줄 수 있는 개체인가 - 그림(도형이 아니다: shape 필드도 type "shape" 도 없다. 슬라이드 어댑터 toShape 는 그림(액자 효과가 아닌 것)만 shape 를 빼고 넘긴다) */
  const canBorder = (o) => !!o && !o.shape && o.type !== "shape";
  /** 회전 · 뒤집기를 할 수 있는 개체(공용 모형 - 페이지 · 시트 개체 · 슬라이드는 toShape 뒤) - 있음 · 잠기지 않음 · 선 · 화살표 아님 · 차트 아님(0.26.59).
   *  패널 회전 · 뒤집기 칸 · 메뉴 회전 묶음 · 기능 찾기 · 회전 손잡이가 모두 이 판정으로 대상을 고른다(여럿 중 잠긴 것 · 선은 건너뛴다) */
  const canTurn = (o) => !!o && !o.locked && !isLine(o) && o.type !== "chart";
  /** 그림 테두리 { c, w, dash } | null(없음) */
  const borderOf = (o) => (o && o.border && typeof o.border === "object" ? o.border : null);
  const r1 = (v) => Math.round(v * 10) / 10;
  /** 그림 효과(페이지 그림 개체 · 시트 그림 · 슬라이드 그림) - 0.26.63 부터 세 편집기 같은 다섯(shape_style.IMAGE_EFFECTS) · 도형 효과는 빛 · 부드러운 가장자리(SHAPE_EFFECTS) */
  const EFFECTS = ["round", "circle", "softEdge", "frame", "glow"], SHAPE_EFFECTS = ["glow", "softEdge"], LEVELED = ["round", "softEdge", "frame", "glow"];
  /** 효과 필드(효과를 '없음'으로 하면 모두 지운다) - shape_style.FX_KEYS 와 같다 */
  const FX_KEYS = ["effect", "effectLevel", "effectColor", "frameColor", "frameWidth"];
  /** 그림 효과 고르기 목록 [[값, 이름]…](세 화면 같은 이름 · 차례 - 슬라이드 서식 줄 select 는 뒤에 액자 · 빛을 더한다 = EFFECT_ALL) */
  const EFFECT_LIST = [["", "없음"], ["round", "둥근 모서리"], ["circle", "원"], ["softEdge", "부드러운 가장자리"]];
  const EFFECT_ALL = [...EFFECT_LIST, ["frame", "액자(흰 테두리·그림자)"], ["glow", "빛(글로우)"]];  // 그림 효과 칸(0.26.63 - 세 편집기 같은 여섯)
  const FX_TIP = { circle: "원 모양" };  // 효과 단추 풍선말 중 목록 이름과 다른 것(0.26.63 - 사전의 '원' 은 도형 이름 Ellipse 라 효과는 '원 모양' = Circle)
  const SHAPE_EFFECT_LIST = [["", "없음"], ["glow", "빛"], ["softEdge", "부드러운 가장자리"]];  // 도형 효과 칸(슬라이드 도형과 같은 셋)
  /** 그림 톤(tone - 슬라이드 그림과 같은 값 · render.js TONE · shape_style.TONES) - "" = 원본(키 없음) */
  const TONES = ["gray", "blur", "dim", "sepia"], TONE_LIST = [["", "원본"], ["gray", "흑백"], ["blur", "흐리게"], ["dim", "어둡게"], ["sepia", "세피아"]];
  /** 효과를 value 로 바꾸고 새 효과에 안 맞는 필드를 지운다(세 편집기 공용 정리 - 0.26.63 · o 를 고쳐 돌려준다 · 값 검사는 부르는 쪽).
   *  "" = 효과 필드 다섯(FX_KEYS) 모두 삭제 · 세기 없는 효과(원) = effectLevel 삭제 · 빛이 아니면 effectColor · 액자가 아니면 frameColor · frameWidth 삭제(수준은 남긴다) */
  function setFx(o, value) {
    if (!value) { for (const k of FX_KEYS) delete o[k]; return o; }
    o.effect = value; if (!LEVELED.includes(value)) delete o.effectLevel;
    if (value !== "glow") delete o.effectColor;
    if (value !== "frame") { delete o.frameColor; delete o.frameWidth; }
    return o;
  }
  /** 도형 효과를 줄 수 있는 공용 모형 - 도형(shape 가 있다)이고 선 · 화살표가 아니다 */
  const canFx = (o) => !!o && !!o.shape && !isLine(o);
  const HEX6 = /^#[0-9a-f]{6}$/i;
  /** 그림 자르기 - 한 변의 최대 비율(render.js elImage · page-render.js cropBox · shape_style.CROP_MAX 와 같다) · 한 변씩 바꾸는 키 → 자리 */
  const CROP_MAX = 0.95, CROP_KEYS = { cropL: 0, cropT: 1, cropR: 2, cropB: 3 };
  /** 지금 자르기 [왼, 위, 오른, 아래](비율 · 0~0.95 로 묶음) - 없으면 [0, 0, 0, 0] */
  const cropOf = (o) => { const c = o && Array.isArray(o.crop) ? o.crop : []; return [0, 1, 2, 3].map((i) => Math.max(0, Math.min(CROP_MAX, +c[i] || 0))); };
  /** 그림자 기본값(shadow true) - render.js SHADOW_DEF · page-render.js · shape_style.SHADOW_DEF 와 같다 */
  const SHADOW_DEF = { blur: 6, dx: 2, dy: 3, color: "#000000", alpha: 0.3 };
  const SH_KEYS = { shblur: "blur", shdx: "dx", shdy: "dy", shc: "color", shalpha: "alpha" };
  /** 그림자 값(기본값을 채운 것) - 그림자가 없으면 null */
  const shadowOf = (o) => (o && o.shadow ? { ...SHADOW_DEF, ...(typeof o.shadow === "object" ? o.shadow : {}) } : null);
  /** 그라데이션 채움이면 { angle, colors: [색…], raw: 정지점 원본 } - 아니면 null */
  function gradOf(f) {
    if (!f || typeof f !== "object" || !f.gradient || typeof f.gradient !== "object" || !Array.isArray(f.gradient.stops)) return null;
    const raw = f.gradient.stops, colors = raw.map((s) => (typeof s === "string" ? s : Array.isArray(s) && typeof s[1] === "string" ? s[1] : ""));
    if (colors.length < 2 || colors.some((c) => !c)) return null;
    const a = +f.gradient.angle;
    return { angle: isFinite(a) ? ((a % 360) + 360) % 360 : 0, colors, raw };
  }
  /** 한 끝의 화살촉 {type, size} | null(없음) - arrowStart · arrowEnd 가 있으면 그것, 없으면 옛 head(삼각 · 크게 - 화살표는 head 없음 = end · 그 밖은 없음 = none).
   *  render.js arrowOf · common.arrow_of 와 같은 규칙(그쪽은 요소 type · 여기는 공용 모형 shape) */
  function arrowOf(o, end) {
    if (!o) return null;
    const a = o[end === "start" ? "arrowStart" : "arrowEnd"];
    if (a && typeof a === "object") return ARROW_TYPES.includes(a.type) && a.type !== "none" ? { type: a.type, size: Object.prototype.hasOwnProperty.call(ARROW_SIZES, a.size) ? a.size : "med" } : null;
    const head = o.head || (o.shape === "arrow" ? "end" : "none");
    return head === "both" || head === end ? { type: "triangle", size: "lg" } : null;
  }
  /** 화살촉 필드만 뽑은 새 객체 { arrowStart?, arrowEnd? }(복사 · 붙여넣기의 공용 꼴에 싣기 - swap = 두 끝을 바꿔 담는다) */
  const endsOf = (o, swap) => { const r = {}; for (const [k, j] of [["arrowStart", "arrowEnd"], ["arrowEnd", "arrowStart"]]) if (o && o[k] && typeof o[k] === "object") r[swap ? j : k] = { ...o[k] }; return r; };
  /** 두 끝이 바뀐 선(끝점을 끌어 시작 · 끝이 뒤집힘)의 화살촉을 따라 옮긴 새 개체(순수) - arrowStart ↔ arrowEnd(head 는 부르는 쪽이 headSwap) */
  function swapEnds(o) {
    if (!o || (!o.arrowStart && !o.arrowEnd)) return o;
    const y = { ...o }; delete y.arrowStart; delete y.arrowEnd;
    if (o.arrowEnd) y.arrowStart = o.arrowEnd;
    if (o.arrowStart) y.arrowEnd = o.arrowStart;
    return y;
  }

  /** 도형 종류를 바꾼 새 도형 - 같은 무리 안에서만(못 바꾸면 o 그대로) · 새 종류가 못 갖는 키(radius · head)를 지운다 */
  function swapShape(o, to, groups) {
    if (!o || canBorder(o) || typeof to !== "string" || to === o.shape) return o;
    const cur = o.shape || "rect", g = (Array.isArray(groups) ? groups : SWAP_GROUPS).find((x) => Array.isArray(x) && x.includes(cur));
    if (!g || !g.includes(to) || LINES.includes(cur) !== LINES.includes(to)) return o;
    const y = { ...o, shape: to };
    if (to !== "rect" && to !== "round") delete y.radius;  // 모서리 - 사각형 · 둥근 사각형만(page_doc · sheet_doc radius 검사)
    if (to !== "arrow") delete y.head;  // 화살 머리 - 화살표만(page_doc · sheet_doc head 검사)
    return y;
  }

  /** 화살촉 한 끝을 고친 새 선(순수 · 0.26.62) - 선 · 화살표만 · part = type(ARROW_TYPES) | size(sm · med · lg) · 모르는 값 · 같은 값이면 o 그대로.
   *  한 끝을 고치면 그 끝을 {type, size} 로 적고(지금 값 = arrowOf - 옛 head 끝은 삼각 · 크게에서 시작) head 도 맞춘다: 화살표는 늘(end = 키 삭제 · 페이지 · 시트 규칙) · 선은 head 가 이미 있을 때만(슬라이드 선 - 페이지 · 시트 선에는 head 가 없다).
   *  끝 값이 옛 꼴(head 로 그리는 것 - 삼각 · 크게 또는 없음)과 같아지면 그 키를 지운다(기본으로 돌아가면 저장 꼴 · 내보낸 XML 이 전과 같다) */
  function setArrow(o, end, part, value) {
    if (!o || !isLine(o)) return o;
    if (part === "type" ? !ARROW_TYPES.includes(value) : !Object.prototype.hasOwnProperty.call(ARROW_SIZES, value)) return o;
    const key = end === "start" ? "arrowStart" : "arrowEnd", cur = arrowOf(o, end) || { type: "none", size: "med" };
    if (cur[part] === value) return o;
    const y = { ...o, [key]: { ...cur, [part]: value } };
    if (o.shape === "arrow" || "head" in o) {
      const hs = !!arrowOf(y, "start"), he = !!arrowOf(y, "end"), h = hs && he ? "both" : hs ? "start" : he ? "end" : "none";
      if (o.shape === "arrow" && h === "end") delete y.head; else y.head = h;
    }
    for (const [k, e] of [["arrowStart", "start"], ["arrowEnd", "end"]]) {  // 옛 꼴과 같으면 키 삭제
      if (!y[k]) continue;
      const z = { ...y }; delete z[k];
      if (JSON.stringify(arrowOf(z, e)) === JSON.stringify(arrowOf(y, e))) delete y[k];
    }
    return JSON.stringify(y) === JSON.stringify(o) ? o : y;
  }
  /** 고친 새 도형 - 못 고치는 값이면 그대로 돌려준다 */
  function apply(o, key, value) {
    if (key === "shape") return swapShape(o, value);  // 도형 바꾸기 - 기본 무리(무리를 넘기려면 swapShape)
    const y = { ...o }, lined = isLine(o), ln = lineOf(o);
    const setLine = (fn) => { if (ln === null) return y; const l = { ...ln }; fn(l); if (Object.keys(l).length) y.line = l; else delete y.line; return y; };
    if (key === "fill") {  // "" = 없음 · 색을 바꿔도 투명도는 남긴다
      if (lined) return o;
      const m = HEX.exec(o.fill || "");
      if (!value) delete y.fill; else y.fill = HEX.test(value) && value.length === 7 && m && m[2] ? value + m[2] : value;
      return y;
    }
    if (key === "ftype") {  // 채움 종류 - grad = 두 색 그라데이션(지금 색 → 회색 · 위에서 아래) · solid = 시작 색 단색 · none = 없음
      if (lined || !CLOSED.includes(o.shape) || o.fillOther) return o;
      const g = gradOf(o.fill);
      if (value === "grad") { if (g || (o.fill && typeof o.fill !== "string")) return o; y.fill = { gradient: { angle: 90, stops: [o.fill || "#ffffff", "#9e9e9e"] } }; return y; }
      if (value === "solid") { if (!g) return o; y.fill = g.colors[0]; return y; }
      if (value === "none") { delete y.fill; return y; }
      return o;
    }
    if (key === "g1" || key === "g2") {  // 그라데이션 시작 · 끝 색(가운데 정지점 · 위치는 그대로)
      const g = gradOf(o.fill); if (!g || !value) return o;
      const i = key === "g1" ? 0 : g.raw.length - 1, stops = g.raw.slice();
      stops[i] = typeof stops[i] === "string" ? value : [stops[i][0], value, ...stops[i].slice(2)];
      y.fill = { ...o.fill, gradient: { ...o.fill.gradient, stops } }; return y;
    }
    if (key === "gangle") { const g = gradOf(o.fill), v = +value; if (!g || !isFinite(v)) return o; y.fill = { ...o.fill, gradient: { ...o.fill.gradient, angle: ((Math.round(v) % 360) + 360) % 360 } }; return y; }
    if (key === "falpha") { const m = HEX.exec(o.fill || ""); if (lined || !m) return o; y.fill = "#" + m[1] + alphaHex(value); return y; }
    if (key === "lc") return setLine((l) => {  // "" = 검정(기본) · 투명도는 남긴다(기본 검정은 #333333 으로 적어 붙인다)
      const m = HEX.exec(l.c || ""), aa = m && m[2] ? m[2] : "";
      if (aa && (!value || (HEX.test(value) && value.length === 7))) l.c = (value || "#333333") + aa; else if (value) l.c = value; else delete l.c;
    });
    if (key === "lalpha") return setLine((l) => {
      const m = HEX.exec(l.c || "#333333"); if (!m) return;
      const a = alphaHex(value);
      if (!a && m[1].toLowerCase() === "333333") delete l.c; else l.c = "#" + m[1] + a;
    });
    if (key === "dash") {
      if (value === "none") { if (lined) return o; y.line = null; return y; }
      const l = { ...(ln || {}) }; if (value === "solid") delete l.dash; else if (typeof value === "string" && Object.prototype.hasOwnProperty.call(DASH_PAT, value)) l.dash = value; else return o;  // 선 모양 9종(DASH_PAT - 슬라이드와 같은 이름)
      if (Object.keys(l).length) y.line = l; else delete y.line;
      return y;
    }
    if (key === "lw") { const v = +value; if (!isFinite(v)) return o; return setLine((l) => { l.w = Math.max(0, Math.min(20, Math.round(v * 100) / 100)); }); }
    if (key === "rot") { const v = +value; if (!canTurn(o) || !isFinite(v)) return o; const r = ((Math.round(v * 10) / 10) % 360 + 360) % 360; if (r) y.rot = r; else delete y.rot; return y; }
    if (key === "flipH" || key === "flipV") {  // 좌우 · 상하 뒤집기(0.26.59 - 닫힌 도형 · 글 상자 · 그림 · 슬라이드와 같은 필드) - "toggle" = 지금의 반대 · "1" = 켬 · 그 밖 = 끔(키 삭제) · 선 · 화살표는 그대로(기울기는 flip)
      if (!canTurn(o)) return o;
      if (value === "toggle" ? !o[key] : value === "1" || value === true) y[key] = true; else delete y[key];
      return y;
    }
    if (key === "radius") {
      const v = +value; if (!isFinite(v) || !(o.shape === "rect" || o.shape === "round")) return o;
      y.radius = Math.max(0, Math.min(r1(Math.min(+o.w || 0, +o.h || 0) / 2), r1(v))); return y;
    }
    if (key === "head") {  // 화살 머리 방향 - 화살표만 · none | start | end | both(슬라이드 화살표와 같은 표기) · end(기본)를 고르면 키 삭제 · 모르는 값은 그대로
      if (o.shape !== "arrow" || !HEADS.includes(value)) return o;
      const dropEnds = (z) => { for (const [k, e] of [["arrowStart", "start"], ["arrowEnd", "end"]]) if (z[k] && (z[k].type !== "none") !== (value === "both" || value === e)) delete z[k]; return z; };  // 따로 고른 화살촉이 새 방향과 어긋나면 그 끝은 옛 꼴로(슬라이드 setHead 와 같다)
      if (value !== "end") { y.head = value; return dropEnds(y); }
      delete y.head; dropEnds(y);
      return JSON.stringify(y) === JSON.stringify(o) ? o : y;
    }
    const am = /^arrow(Start|End)\.(type|size)$/.exec(key);
    if (am) return setArrow(o, am[1] === "Start" ? "start" : "end", am[2], value);
    if (key === "shadow") { if (lined) return o; if (value && value !== "0") { if (!o.shadow) y.shadow = true; } else delete y.shadow; return y; }  // 이미 켜져 있으면(값 객체 포함) 그대로
    if (SH_KEYS[key]) {  // 그림자 값 - 켜져 있을 때만 · 바꾼 키만 적고 기본값과 같아지면 지운다(다 지워지면 true)
      if (lined || !o.shadow) return o;
      const k = SH_KEYS[key]; let v;
      if (key === "shc") { if (!value) v = SHADOW_DEF.color; else if (HEX.test(value)) v = base6(value).toLowerCase(); else return o; }  // 토큰은 받지 않는다(#RRGGBB 만)
      else {
        const n = +value; if (value === "" || value == null || !isFinite(n)) return o;
        v = key === "shalpha" ? Math.round((1 - Math.max(0, Math.min(100, n)) / 100) * 100) / 100 : key === "shblur" ? Math.max(0, Math.min(100, r1(n))) : Math.max(-100, Math.min(100, r1(n)));
      }
      const sh = typeof o.shadow === "object" ? { ...o.shadow } : {};
      if (k === "color" ? same(v, SHADOW_DEF.color) : v === SHADOW_DEF[k]) delete sh[k]; else sh[k] = v;
      y.shadow = Object.keys(sh).length ? sh : true; return y;
    }
    if (key === "bdash" || key === "bc" || key === "bw" || key === "balpha") {  // 그림 테두리 - 도형에는 없다 · 없을 때는 bdash 로만 켠다(bc · bw · balpha 는 그대로)
      const bd = borderOf(o); if (!canBorder(o)) return o;
      if (key === "bdash" && value === "none") { if (!bd) return o; delete y.border; return y; }
      if (!bd && key !== "bdash") return o;
      const b = { ...(bd || { w: 1 }) };
      if (key === "bdash") { if (value === "solid") delete b.dash; else if (typeof value === "string" && Object.prototype.hasOwnProperty.call(DASH_PAT, value)) b.dash = value; else return o; }  // 선 모양 9종(0.26.65 - 도형 선 dash 와 같은 DASH_PAT 이름)
      else if (key === "bc") { const m = HEX.exec(b.c || ""), aa = m && m[2] ? m[2] : ""; if (aa && (!value || (HEX.test(value) && value.length === 7))) b.c = (value || "#333333") + aa; else if (value) b.c = value; else delete b.c; }  // lc 와 같은 규칙
      else if (key === "bw") { const v = +value; if (!isFinite(v)) return o; b.w = Math.max(0.25, Math.min(20, Math.round(v * 100) / 100)); }
      else { const m = HEX.exec(b.c || "#333333"); if (!m) return o; const a = alphaHex(value); if (!a && m[1].toLowerCase() === "333333") delete b.c; else b.c = "#" + m[1] + a; }  // lalpha 와 같은 규칙
      if (typeof b.w !== "number") b.w = 1;  // 테두리가 있다는 표시 - 빈 객체 {} 를 남기지 않게 굵기는 늘 적는다
      y.border = b; return y;
    }
    if (key === "effect") {  // 효과 - 그림(EFFECTS) · 닫힌 도형(SHAPE_EFFECTS - 0.26.63) · "" = 없음(효과 필드 FX_KEYS 모두 삭제) · circle 은 수준이 없어 effectLevel 삭제 · 수준은 남긴다 · 빛이 아니면 빛 색 · 액자가 아니면 액자 색 · 두께 삭제
      const list = canBorder(o) ? EFFECTS : canFx(o) ? SHAPE_EFFECTS : null; if (!list) return o;
      if (!value) { if (!FX_KEYS.some((k) => k in o)) return o; return setFx(y, ""); }
      if (!list.includes(value)) return o;
      return setFx(y, value);
    }
    if (key === "effectLevel") {  // 효과 세기 1 · 2 · 3(슬라이드와 같이 고른 수준을 숫자로 적는다) - 세기가 있는 효과일 때만(원은 없다)
      const v = +value, ok = canBorder(o) ? LEVELED.includes(o.effect) : canFx(o) && SHAPE_EFFECTS.includes(o.effect);
      if (!ok || ![1, 2, 3].includes(v)) return o;
      y.effectLevel = v; return y;
    }
    if (key === "effectColor" || key === "frameColor") {  // 빛 색(빛일 때) · 액자 색(그림 액자일 때) - #RRGGBB(끝 투명도 두 자리는 버린다) · "" = 기본(키 삭제)
      const ok = key === "effectColor" ? o.effect === "glow" && (canBorder(o) || canFx(o)) : o.effect === "frame" && canBorder(o); if (!ok) return o;
      if (!value) { if (!(key in o)) return o; delete y[key]; return y; }
      const c = base6(String(value)); if (!HEX6.test(c)) return o;
      y[key] = c; return y;
    }
    if (key === "frameWidth") {  // 액자 두께 - 값 = pt(세 편집기 같은 '굵기(pt)' 단위) → 저장은 px(슬라이드 frameWidth 와 같다 · lwPx - 같은 pt 면 옛 px 그대로) · "" = 수준 기본(키 삭제) · 1~40px
      if (!canBorder(o) || o.effect !== "frame") return o;
      if (value === "" || value == null) { if (!("frameWidth" in o)) return o; delete y.frameWidth; return y; }
      const v = +value; if (!isFinite(v) || v <= 0) return o;
      y.frameWidth = Math.max(1, Math.min(40, lwPx(v, o.frameWidth))); return y;
    }
    if (key === "tone") {  // 그림 톤(0.26.63 - 슬라이드 그림과 같은 값) - 그림만 · "" = 원본(키 삭제)
      if (!canBorder(o)) return o;
      if (!value) { if (!("tone" in o)) return o; delete y.tone; return y; }
      if (!TONES.includes(value)) return o;
      y.tone = value; return y;
    }
    if (key === "crop") {  // 그림 자르기 [왼, 위, 오른, 아래] 비율 - 그림만 · "" · null = 없음(키 삭제) · 넷 다 0 이면 키 삭제 · 왼+오른 또는 위+아래가 0.95 를 넘으면 그대로
      if (!canBorder(o)) return o;
      if (value === "" || value == null) { if (!("crop" in o)) return o; delete y.crop; return y; }
      if (!Array.isArray(value) || value.length !== 4) return o;
      const c = value.map((v) => +v);
      if (c.some((v) => !isFinite(v))) return o;
      const n = c.map((v) => Math.round(Math.max(0, Math.min(CROP_MAX, v)) * 10000) / 10000);
      if (n[0] + n[2] > CROP_MAX + 1e-9 || n[1] + n[3] > CROP_MAX + 1e-9) return o;
      if (!n.some((v) => v)) { if (!("crop" in o)) return o; delete y.crop; return y; }
      y.crop = n; return y;
    }
    if (Object.prototype.hasOwnProperty.call(CROP_KEYS, key)) {  // 한 변씩(% 숫자 0~95) - 나머지 변은 지금 값 그대로 · 규칙은 crop 과 같다
      const v = +value; if (!canBorder(o) || value === "" || value == null || !isFinite(v)) return o;
      const c = cropOf(o); c[CROP_KEYS[key]] = Math.max(0, Math.min(95, v)) / 100;
      return apply(o, "crop", c);
    }
    if (key === "opacity") {  // 그림 투명도 - 값 = 투명도 %(0 = 불투명 · 0~100 으로 묶음) → opacity = 1 - %/100(소수 둘째 자리) · 1 이면 키 삭제(페이지 투명도 칸과 같은 계산)
      const v = +value; if (!canBorder(o) || value === "" || value == null || !isFinite(v)) return o;
      const op = Math.round((1 - Math.max(0, Math.min(100, v)) / 100) * 100) / 100;
      if (op < 1) { y.opacity = op; return y; }
      if (!("opacity" in o)) return o; delete y.opacity; return y;
    }
    if (key === "alt") {  // 그림 대체 텍스트 - 글(앞뒤 공백 제거) · 비면 키 삭제(시트 그림의 대체 텍스트 칸과 같은 규칙)
      if (!canBorder(o) || (value != null && typeof value !== "string")) return o;
      const v = (value || "").trim();
      if (v) { y.alt = v; return y; }
      if (!("alt" in o)) return o; delete y.alt; return y;
    }
    return o;
  }

  const seg = (key, list, now) => `<div class="pseg">${list.map(([v, l]) => `<button type="button" data-ns="${key}" data-v="${esc(v)}" class="${same(v, now) ? "on" : ""}">${esc(l)}</button>`).join("")}</div>`;
  const withNow = (list, now) => (now && !list.some(([v]) => same(v, now)) ? [...list, [now, "지금 색"]] : list);
  // 색 칸 끝의 분리형 단추(NexaColor.button - 세 화면 같은 모양): 왼쪽 [data-ns-last] = 마지막 색 바로 적용 · 오른쪽 [data-ns-more] = 공용 색 창(채움 · 선 · 테두리는 투명도 줄까지)
  //   마지막 색 = 공용 색 종류(채움 fill · 선 · 테두리 line - 세 화면이 같은 기억 · 색 값으로 풀어 적는다). NexaColor 가 없으면(노드 시험) 전의 [색…] 단추
  const KIND_OF = { fill: "fill", lc: "line", bc: "line" }, ALPHA_OF = { fill: "falpha", lc: "lalpha", bc: "balpha" };
  const more = (html, key, now) => html.replace(/<\/div>$/, (root.NexaColor && root.NexaColor.button
    ? root.NexaColor.button({ key: KIND_OF[key], cls: "nx-ns-cb", title: key === "fill" ? "채움 색" : key === "bc" ? "테두리 색" : "선 색", moreTitle: "다른 색 고르기(테마 색 · 표준 색 · 직접 고르기 · 투명도)",
      attr: `data-ns-more="${key}" data-now="${esc(now || "")}"`, mainAttr: `data-ns-last="${key}"` })
    : `<button type="button" data-ns-more="${key}" data-now="${esc(now || "")}" title="다른 색 고르기(표준 색 · 직접 고르기)">색…</button>`) + "</div>");
  /** 선 굵기 묶음 끝의 분리형 단추(공용 '마지막 선 모양' lstyle = {w(pt), dash} - 세 화면 같은 기억): 왼쪽 [data-ns-lstyle] = 마지막 굵기 · 모양 바로 · 오른쪽 [data-ns-lsmenu] = 굵기 · 모양 목록
   *  단위가 px 인 화면(슬라이드)은 data-lwu="px" - 적을 때 px = pt ÷ 0.75 */
  const lineMore = (html, unit, w, dash) => (root.NexaColor && root.NexaColor.splitButton
    ? html.replace(/^<div class="pseg"/, `<div class="pseg" data-lwu="${esc(unit)}"`).replace(/<\/div>$/, root.NexaColor.splitButton({ kind: "lstyle", def: { w: 1, dash: "solid" }, cls: "nx-ns-cb", title: "마지막 선 모양(굵기 · 모양)", swatch: root.NexaColor.lineSwatch, label: root.NexaColor.lineLabel,
      mainAttr: `data-ns-lstyle="1" data-lwu="${esc(unit)}"`, attr: `data-ns-lsmenu="1" data-lwu="${esc(unit)}" data-now="${esc(JSON.stringify({ w: unit === "px" ? +(+w * 0.75).toFixed(2) : +w, dash: dash || "solid" }))}"`, moreTitle: "선 굵기 · 모양 고르기" }) + "</div>")
    : html);
  const num = (key, v, step, min, max) => `<input type="number" data-ns="${key}" step="${step || 1}"${min !== undefined ? ` min="${min}"` : ""}${max !== undefined ? ` max="${max}"` : ""} value="${esc(v)}">`;

  /** 속성 칸(순서 = 채움 → (그라데이션 색 → 방향) → 채움 투명도 → 선 → 선 색 → 선 굵기 → 굵기(pt) → 선 투명도 → (머리 - 화살표만) → 회전 → 모서리 → 그림자)
   *  opt: unit "mm" | "px"(모서리) · tokens [[값, 이름]…](선 색 단추에 더함) · lwUnit 굵기 단위 이름(기본 pt - 슬라이드는 px) · lw0 굵기 기본값(기본 1) ·
   *       no [칸…] 숨길 칸 · only [칸…] 이 칸만(칸 이름 = fill · falpha · line(선 · 선 색 · 굵기 묶음) · lalpha · head(화살 머리) · arrow(화살촉 종류 · 크기 - 선 · 화살표 · 0.26.62) · rot · radius · shadow · border(그림 테두리 묶음)) - 화면 고유 칸을 사이에 끼울 때 나눠 부른다
   *       kind "image" = 그림 칸(테두리 → 테두리 색 → 테두리 굵기 → 굵기(pt) → 테두리 투명도 → 그림자 → 효과 → 효과 세기 → 자르기)만 - 도형 칸(채움 · 선 · 모서리)은 내지 않는다(no · only 의 칸 이름 border · shadow · effect · crop)
   *         · 켤 때만 나오는 그림 칸 - opacity(투명도 % · 자르기 뒤 - opt.opacity true) · alt(대체 텍스트 · 맨 끝 - opt.alt true) · only 에 적어도 나온다(no 가 이긴다)
   *  o.fillOther = 공용 모형으로 못 옮긴 채움(그라데이션 등)이 있다 - '없음' 대신 꺼진 '그라데이션' 단추가 켜진 것으로 보인다
   *  opt.shape = [[이름, 보이는 글]…] 을 넘길 때만 맨 앞에 '모양' 칸(select data-ns="shape" · 칸 이름 shape) - 지금 도형과 같은 무리(opt.shapeGroups · 없으면 SWAP_GROUPS)만 보이고
   *       바꿀 것이 없으면 내지 않는다 · bind 의 a.shapeGroups 를 같은 무리로 준다. opt.shape 가 없으면 전과 같은 글
   *  opt.mixed = [칸…] 여러 개를 골라 값이 서로 다른 칸(fill 채움 · dash 선 · lc 선 색 · lw 선 굵기 · shadow 그림자) - 라벨 옆 '섞임'(data-mixed) · 켜진 단추 없음 · 숫자 칸은 빈 값(placeholder 섞임 - bind 가 빈 값은 넘기지 않는다) ·
   *       그림자가 섞이면 값 줄을 내지 않는다. 판정은 부르는 쪽(같이 고치는 대상을 안다) - 없으면 전과 같은 글 */
  /** 여러 개체(공용 모형)의 값이 서로 다른 칸 이름들 - rows 의 opt.mixed 에 그대로 넘긴다. 하나 이하면 [] */
  function mixedOf(list) {
    const l = (list || []).filter(Boolean); if (l.length < 2) return [];
    const ln = (o, k, d) => (o.line === null ? null : o.line && o.line[k] !== undefined ? o.line[k] : d);
    const get = { fill: (o) => o.fill || "", dash: (o) => (o.line === null ? "none" : (o.line && o.line.dash) || "solid"), lc: (o) => ln(o, "c", ""), lw: (o) => ln(o, "w", 1), shadow: (o) => o.shadow || "" };
    return Object.keys(get).filter((k) => { const a = JSON.stringify(get[k](l[0])); return l.some((o) => JSON.stringify(get[k](o)) !== a); });
  }
  function rows(o, opt = {}) {
    if (opt.kind === "image") return imageRows(o, opt);
    const mx = (k) => Array.isArray(opt.mixed) && opt.mixed.includes(k), mt = (k) => (mx(k) ? ` <span class="hint" data-mixed="${k}">섞임</span>` : ""), NONE = "\u0000\u0000";
    const lined = isLine(o), closed = CLOSED.includes(o.shape), ln = lineOf(o), unit = opt.unit === "px" ? "px" : "mm", lwUnit = opt.lwUnit || "pt", lw0 = opt.lw0 === undefined ? 1 : +opt.lw0;  // lw0 = 굵기를 적지 않았을 때의 값(슬라이드 선·화살표는 2px)
    const show = (k) => (opt.only ? opt.only.includes(k) : !(opt.no || []).includes(k));
    const grad = o.fillOther ? null : gradOf(o.fill), other = !!o.fillOther || !!grad, fillNow = other ? "" : base6(o.fill), lcNow = ln && same(base6(ln.c), "#333333") ? "" : ln ? base6(ln.c) : "";
    const fills = [["", "없음"], ["#ffffff", "흰색"], ["#eeeeee", "회색"], ["#fff59d", "노랑"]];
    const lcs = [["", "검정"], ...(opt.tokens || []), ["#999999", "회색"]];
    const defRadius = o.shape === "round" ? (unit === "px" ? Math.round(Math.min(+o.w || 0, +o.h || 0) / 6) : r1(Math.min(+o.w || 0, +o.h || 0) / 6)) : 0;
    let h = "";
    if (Array.isArray(opt.shape) && show("shape")) {  // 도형 바꾸기(켤 때만 - 맨 앞) - 지금 도형과 같은 무리(swapShape 로 바꿀 수 있는 것)만 · 시트 '모양' 칸과 같은 라벨 · select
      const now = o.shape || "rect", list = opt.shape.filter(([v]) => v === now || swapShape(o, v, opt.shapeGroups) !== o);
      if (list.length > 1) h += `<label>모양</label><select data-ns="shape">${list.map(([v, l]) => `<option value="${esc(v)}"${v === now ? " selected" : ""}>${esc(l)}</option>`).join("")}</select>`;
    }
    const sw = (c) => `<i style="display:inline-block;width:10px;height:10px;border:1px solid #999;vertical-align:-1px;background:${HEX.test(c) ? esc(c) : "transparent"}"></i> `;
    if (closed && show("fill")) h += `<label>채움${mt("fill")}</label>${more(seg("fill", withNow(fills, mx("fill") ? "" : fillNow), mx("fill") ? NONE : other ? "\u0000" : fillNow).replace(/<\/div>$/, o.fillOther ? `<button type="button" class="on" disabled title="그라데이션·투명도 채움 - 색을 고르면 단색으로 바뀐다">그라데이션</button></div>`
      : `<button type="button" data-ns="ftype" data-v="grad" class="${grad && !mx("fill") ? "on" : ""}" title="두 색 그라데이션 채움 - 색을 고르면 단색으로 돌아간다">그라데이션</button></div>`), "fill", other ? "" : o.fill)}`;
    if (closed && show("fill") && grad) {
      const c1 = grad.colors[0], c2 = grad.colors[grad.colors.length - 1];
      h += `<label>그라데이션 색</label><div class="pseg"><button type="button" data-ns-more="g1" data-now="${esc(c1)}" title="시작 색 고르기">${sw(c1)}시작…</button><button type="button" data-ns-more="g2" data-now="${esc(c2)}" title="끝 색 고르기">${sw(c2)}끝…</button></div>`;
      h += `<label>방향</label>${seg("gangle", [["0", "→"], ["45", "↘"], ["90", "↓"], ["135", "↙"]], String(grad.angle))}`;
    }
    if (closed && show("falpha") && HEX.test(o.fill || "")) h += `<label>채움 투명도(%)</label>${num("falpha", alphaPct(o.fill), 5, 0, 100)}`;
    if (show("line")) h += `<label>선${mt("dash")}</label>${dashRow(o, { bare: true, mixed: mx("dash") })}`;  // 선 모양 - 공용 그림 단추(dashRow · 0.26.62 - 세 편집기 같은 9가지 · data-ns="dash" 그대로)
    if (ln !== null && show("line")) {
      h += `<label>선 색${mt("lc")}</label>${more(seg("lc", withNow(lcs, mx("lc") ? "" : lcNow), mx("lc") ? NONE : lcNow), "lc", mx("lc") ? "" : ln.c)}`;
      h += `<label>선 굵기${mt("lw")}</label>${lineMore(seg("lw", [["0.5", "가늘게"], ["1", "보통"], ["2", "굵게"]], mx("lw") ? NONE : String(ln.w === undefined ? lw0 : ln.w)), lwUnit, ln.w === undefined ? lw0 : ln.w, ln.dash)}`;
      h += `<label>굵기(${lwUnit})</label>${(mx("lw") ? num("lw", "", 0.25, 0, 20).replace("<input ", '<input placeholder="섞임" data-mixed="lw" ') : num("lw", ln.w === undefined ? lw0 : ln.w, 0.25, 0, 20)).replace(/>$/, ` data-lwu="${esc(lwUnit)}">`)}`;
      if (show("lalpha") && (!ln.c || HEX.test(ln.c))) h += `<label>선 투명도(%)</label>${num("lalpha", alphaPct(ln.c), 5, 0, 100)}`;
    }
    if (o.shape === "arrow" && show("head")) h += `<label>머리</label>${seg("head", [["none", "없음"], ["end", "끝"], ["start", "시작"], ["both", "양쪽"]], HEADS.includes(o.head) ? o.head : "end")}`;  // 화살 머리 - 슬라이드 머리 칸과 같은 라벨 · 문구 · 순서(슬라이드는 자체 칸이라 no 로 뺀다)
    if (lined && show("arrow")) h += arrowRow(o);  // 화살촉 종류 · 크기(0.26.62 - 선 · 화살표 · 세 편집기 같은 칸)
    if (!lined && show("rot")) h += `<label>회전(°)</label>${num("rot", o.rot || 0, 1)}`;
    if ((o.shape === "rect" || o.shape === "round") && show("radius")) h += `<label>모서리(${unit})</label>${num("radius", typeof o.radius === "number" ? o.radius : defRadius, unit === "px" ? 1 : 0.5, 0)}`;
    if (!lined && show("shadow")) h += mx("shadow") ? `<label>그림자${mt("shadow")}</label>${seg("shadow", [["", "없음"], ["1", "있음"]], NONE)}` : shadowRows(o);
    if (canFx(o) && show("effect")) h += effectRow(o, { kind: "shape" });  // 도형 효과(빛 · 부드러운 가장자리 - 0.26.63 · 그림자 뒤 · 세 편집기 같은 그림 단추)
    return h;
  }
  /** 그림자 칸 - 없음 / 있음 · 켜져 있으면 아래에 값 한 줄(흐림 · 가로 · 세로 px · 색 · 투명도 %) - 도형 · 그림 같은 칸 */
  function shadowRows(o) {
    const s = shadowOf(o);
    let h = `<label>그림자</label>${seg("shadow", [["", "없음"], ["1", "있음"]], s ? "1" : "")}`;
    if (!s) return h;
    const n = (key, v, step, min, max, title) => `<input type="number" data-ns="${key}" step="${step}" min="${min}" max="${max}" value="${esc(v)}" title="${esc(title)}" style="width:52px">`;
    const t = (w) => `<span style="color:var(--ink2,#666)">${w}</span>`, cNow = same(s.color, SHADOW_DEF.color) ? "" : s.color;
    h += `<label>그림자 값</label><div class="pseg" style="align-items:center">${t("흐림")}${n("shblur", s.blur, 1, 0, 100, "흐림(px)")}${t("가로")}${n("shdx", s.dx, 1, -100, 100, "가로 거리(px - 오른쪽 +)")}${t("세로")}${n("shdy", s.dy, 1, -100, 100, "세로 거리(px - 아래 +)")}`
      + `<button type="button" data-ns-more="shc" data-now="${esc(cNow)}" title="그림자 색 고르기"><i style="display:inline-block;width:10px;height:10px;border:1px solid #999;vertical-align:-1px;background:${esc(s.color)}"></i> 색…</button>`
      + `${t("투명도(%)")}${n("shalpha", Math.round((1 - s.alpha) * 100), 5, 0, 100, "그림자 투명도(%) - 0 = 불투명")}</div>`;
    return h;
  }
  /** 그림 칸(순서 = 테두리 → 테두리 색 → 테두리 굵기 → 굵기(pt) → 테두리 투명도 → 그림자 → 그림자 값 → 효과 → 효과 세기 → 자르기 → (투명도) → (대체 텍스트)) - 도형의 선 · 그림자 칸과 같은 컨트롤 · 같은 규칙(테두리는 없음이 기본인 것만 다르다)
   *  투명도 · 대체 텍스트는 켤 때만(opt.opacity · opt.alt true 또는 only 에 적을 때 - 자체 칸이 있는 화면에 두 번 나오지 않게) */
  function imageRows(o, opt) {
    const show = (k) => (opt.only ? opt.only.includes(k) : !(opt.no || []).includes(k)), lwUnit = opt.lwUnit || "pt", b = borderOf(o);
    const want = (k) => (opt.only ? opt.only.includes(k) : opt[k] === true && !(opt.no || []).includes(k));  // 켤 때만 나오는 칸
    let h = "";
    if (show("border") && o.effect !== "frame") {  // 액자면 테두리 칸 없음(0.26.63 - 액자가 이긴다 · 슬라이드 imgBorderable 과 같다)
      h += dashRow({ line: b ? { dash: b.dash } : null }, { key: "bdash", label: "테두리", group: "테두리 모양" });  // 테두리 모양 = 선 모양 그림 단추(0.26.65 - 도형 선과 같은 9가지 · 없음 · sysDot 은 점선 단추가 켜진다)
      if (b) {
        const now = same(base6(b.c), "#333333") ? "" : base6(b.c), w = typeof b.w === "number" ? b.w : 1;
        h += `<label>테두리 색</label>${more(seg("bc", withNow([["", "검정"], ...(opt.tokens || []), ["#999999", "회색"]], now), now), "bc", b.c)}`;
        h += `<label>테두리 굵기</label>${seg("bw", [["0.5", "가늘게"], ["1", "보통"], ["2", "굵게"]], String(w))}`;
        h += `<label>굵기(${lwUnit})</label>${num("bw", w, 0.25, 0.25, 20)}`;
        if (!b.c || HEX.test(b.c)) h += `<label>테두리 투명도(%)</label>${num("balpha", alphaPct(b.c), 5, 0, 100)}`;
      }
    }
    if (show("shadow")) h += shadowRows(o);  // 그림 그림자 - 도형과 같은 칸
    if (show("effect")) h += effectRow(o, { kind: "image", tokens: opt.tokens });  // 그림 효과 - 공용 그림 단추(effectRow · 0.26.63 - 세 편집기 같은 여섯 · 세기 · 빛 색 · 액자 색 · 두께)
    if (show("tone")) h += toneRow(o);  // 그림 톤(0.26.63 - 세 편집기 같은 그림 단추)
    if (show("crop")) {  // 그림 자르기 - 왼 · 위 · 오른 · 아래 %(그림자 값 칸과 같은 숫자 칸 · 같은 bind 경로) · 자르기가 있으면 '자르기 없음'
      const c = cropOf(o), on = c.some((v) => v), t = (w) => `<span style="color:var(--ink2,#666)">${w}</span>`;
      const n = (key, i, title) => `<input type="number" data-ns="${key}" step="1" min="0" max="95" value="${Math.round(c[i] * 100)}" title="${esc(title)}" style="width:52px">`;
      h += `<label>자르기(%)</label><div class="pseg" style="align-items:center">${t("왼")}${n("cropL", 0, "왼쪽을 자를 비율(%)")}${t("위")}${n("cropT", 1, "위를 자를 비율(%)")}${t("오른")}${n("cropR", 2, "오른쪽을 자를 비율(%)")}${t("아래")}${n("cropB", 3, "아래를 자를 비율(%)")}`
        + `${on ? `<button type="button" data-ns="crop" data-v="" title="자르기를 모두 없앤다">자르기 없음</button>` : ""}</div>`;
    }
    if (want("opacity")) h += `<label>투명도(%)</label>${num("opacity", typeof o.opacity === "number" && o.opacity >= 0 && o.opacity < 1 ? Math.round((1 - o.opacity) * 100) : 0, 5, 0, 100)}`;  // 그림 투명도 - 0 = 불투명(페이지 그림 개체의 투명도 칸과 같은 뜻 · 같은 라벨)
    if (want("alt")) h += `<label>대체 텍스트</label><input type="text" data-ns="alt" value="${esc(o.alt || "")}" placeholder="그림 설명(대체 텍스트)">`;  // 대체 텍스트 - 바뀔 때(change) 저장(시트 그림의 대체 텍스트 칸과 같은 라벨)
    return h;
  }

  /** 개체 오른쪽 메뉴의 항목(두 화면 같은 순서) - 머리 → 복제 · 지우기 → 순서(맨 앞 · 앞 · 뒤 · 맨 뒤) → 채움 → 선(그림은 테두리) → 회전 · 그림자 → a.extra(화면 고유) → 속성…
   *   a = { title · kind: "shape" | "image"(채움·선 없음 - 그림이면 테두리 없음 + 선 모양 8 = 속성 칸 단추와 같은 9가지 · 0.26.67) · rotate: false 면 회전 없음 · shadow: 그림자 항목(기본 = rotate 와 같다 - 회전 없이 그림자만이면 rotate false · shadow true) · set(fn) 저장(fn(개체) → 새 개체) · dup() · del() · order(front | fwd | bwd | back) · extra: [항목…] · props() · unit: 선 굵기 단위 이름(기본 pt) · locked: true 면 모양·순서 항목을 끈다 } */
  /*   o.fillOther = 공용 모형으로 못 옮긴 채움(그라데이션 등)이 있다 - '채움 없음'에 ✓ 를 치지 않는다 */
  function menu(o, a) {
    const lined = isLine(o), shape = a.kind !== "image", ln = lineOf(o), it = [], set = (k, v) => () => a.set((x) => apply(x, k, v)), u = a.unit || "pt";  // unit = 선 굵기 단위 이름(슬라이드는 px)
    it.push({ h: a.title });
    if (a.dup) it.push({ label: "복제", key: "Ctrl+D", act: a.dup });
    if (a.del) it.push({ label: a.delLabel || "지우기", key: "Del", act: a.del });
    if (a.lock) it.push(lockItem(!!a.locked, a.lock));  // 잠금 / 잠금 풀기(0.26.58 - 세 편집기 같은 자리 · 잠겨 있어도 켜진 채)
    if (a.order) it.push("-", ...orderItems(a.order));
    if (a.align) it.push(a.align);  // 맞춤 ›(NexaShape.alignMenu - 세 화면 같은 묶음 · 순서 바로 뒤)
    if (shape && !lined) it.push("-", { label: "채움 없음", on: !o.fill && !o.fillOther, act: set("fill", "") }, { label: "채움 - 흰색", on: same(base6(o.fill), "#ffffff"), act: set("fill", "#ffffff") },
      { label: "채움 - 회색", on: same(base6(o.fill), "#eeeeee"), act: set("fill", "#eeeeee") }, { label: "채움 - 노랑", on: same(base6(o.fill), "#fff59d"), act: set("fill", "#fff59d") });
    if (shape) {
      it.push("-");
      if (!lined) it.push({ label: "선 없음", on: ln === null, act: set("dash", "none") });
      it.push({ label: "실선", on: !!ln && (ln.dash || "solid") === "solid", act: set("dash", "solid") }, { label: "긴 점선", on: !!ln && ln.dash === "dash", act: set("dash", "dash") }, { label: "점선", on: !!ln && ln.dash === "dot", act: set("dash", "dot") },
        { label: `선 가늘게 (0.5${u})`, on: !!ln && ln.w === 0.5, act: set("lw", 0.5) }, { label: `선 보통 (1${u})`, on: !!ln && (ln.w === undefined || ln.w === 1), act: set("lw", 1) }, { label: `선 굵게 (2${u})`, on: !!ln && ln.w === 2, act: set("lw", 2) });
    }
    if (!shape && canBorder(o) && o.effect !== "frame") {  // 액자 그림은 테두리 항목 없음(0.26.63 - 액자가 이긴다 · 페이지 · 시트도 슬라이드와 같게) · 그림 테두리(페이지 그림 개체 · 시트 그림 · 슬라이드 그림 - 슬라이드 toShape 가 그림이면 shape 를 빼고 넘긴다 · 액자 그림은 빼지 않아 여기 오지 않는다)
      // 테두리 모양 = 속성 칸 단추(dashRow key bdash)와 같은 값 · 같은 낱말(없음 + DASH_LIST 8 = 9가지 · 0.26.67) · 앞 그림 = dashIcon · sysDot 은 점선이 켜진다(dashRow 와 같다)
      const bd = borderOf(o), bk = !bd ? "none" : bd.dash === "sysDot" ? "dot" : bd.dash || "solid";
      it.push("-", ...[["none", "없음"], ...DASH_LIST].map(([v, l]) => ({ svg: dashIcon(v), label: "테두리 " + l, on: bk === v, act: set("bdash", v) })));
    }
    const rotOn = a.rotate !== false && !lined, shOn = (a.shadow === undefined ? a.rotate !== false : !!a.shadow) && !lined;
    if (rotOn) { const now = +o.rot || 0; it.push("-", ...rotItems(now, (r) => set("rot", r)(), (d) => set("rot", now + d)(), a.flip === false ? null : { h: !!o.flipH, v: !!o.flipV, act: (k) => set("flip" + k, "toggle")() })); }  // 뒤집기 = 고른 것마다 제자리에서(a.set 이 고른 것 모두에)
    if (shOn) { if (!rotOn) it.push("-"); it.push({ label: "그림자", on: !!o.shadow, act: set("shadow", o.shadow ? "" : "1") }); }  // 켜고 끄기만(값은 속성 칸)
    if (a.locked) for (const x of it) if (x && x.act && x.act !== a.dup && x.act !== a.del && x.act !== a.lock) x.disabled = true;  // 잠긴 개체 - 순서·채움·선·회전·그림자는 못 바꾼다(복제 · 잠금 풀기는 된다)
    if (a.locked && a.align) a.align.disabled = true;  // 맞춤 › 묶음도(잠긴 것은 맞추지 않는다)
    if (a.extra && a.extra.length) it.push("-", ...a.extra);
    if (a.link) { const li = linkItems(a.link, !!a.locked); if (li.length) it.push("-", ...li); }  // 링크… · 링크 열기 · 링크 지우기(0.26.65 - 세 편집기 같은 자리 · 속성… 바로 위)
    if (a.props) it.push("-", { label: "속성…", act: a.props });
    return it;
  }

  /** 겹침 순서 항목(세 화면 같은 문구 · 차례 · 단축키 · 그림 - 개체 메뉴 · 슬라이드 위치 조정 메뉴가 같이 쓴다) - order(front | fwd | bwd | back).
   *  단축키 = NexaObjects.keyCmd(Ctrl+] 앞으로 · Ctrl+[ 뒤로 · Alt 를 더하면 맨 앞 · 맨 뒤 - 세 화면 같은 키) · icon = 속성 패널 순서 단추(orderRow)와 같은 그림 */
  function orderItems(order) {
    return ORDERS.map(([how, label, key]) => ({ svg: orderIcon(how), label, key, act: () => order(how) }));  // svg = 이름 칸 안 앞 그림(이름 글은 그대로 - 메뉴를 읽는 쪽이 같은 글을 본다)
  }

  // ---------------------------------------------------------------- 속성 패널 공용 칸 - 크기 묶음 · 배치 순서(0.26.56 · 세 편집기 같은 꼴)
  /** 배치 순서 [값, 이름, 단축키](맨 앞 → 맨 뒤 · 단축키는 NexaObjects.keyCmd 에 있는 것만) */
  const ORDERS = [["front", "맨 앞으로", "Alt+Ctrl+]"], ["fwd", "앞으로 가져오기", "Ctrl+]"], ["bwd", "뒤로 보내기", "Ctrl+["], ["back", "맨 뒤로", "Alt+Ctrl+["]];
  /** 순서 그림(16px · 인라인 SVG · currentColor) - 겹친 사각형 2장(한 칸) · 3장(끝까지)에서 옮길 사각형을 강조색으로 */
  function orderIcon(how) {
    const R = (x, y, on) => `<rect x="${x}" y="${y}" width="8" height="8" rx="1.2" style="fill:${on ? "var(--p,#A91F24)" : "var(--card,#fff)"};stroke:currentColor" stroke-width="1.2"/>`;
    const body = how === "front" ? R(1.5, 1.5, 0) + R(4.5, 4.5, 0) + R(7.5, 7.5, 1) : how === "back" ? R(1.5, 1.5, 1) + R(4.5, 4.5, 0) + R(7.5, 7.5, 0)
      : how === "fwd" ? R(2.5, 2.5, 0) + R(6.5, 6.5, 1) : R(2.5, 2.5, 1) + R(6.5, 6.5, 0);
    return `<svg class="nx-ord-i" viewBox="0 0 17 17" width="16" height="16" aria-hidden="true" focusable="false">${body}</svg>`;
  }
  /** 순서 한 줄(.pp 의 이름표 + 단추 4개) - opt: attr(how) → 단추에 더할 화면 속성 글(기본 data-nso="how" · 슬라이드 · 시트 data-z · 페이지 data-po-ord) ·
   *  can { front, fwd, bwd, back }(false = 못 씀 - 이미 맨 앞 등 · 빠지면 쓸 수 있음) · label(이름표 - 기본 "순서") · bare(true = 이름표 없이 단추 묶음만) */
  function orderRow(opt = {}) {
    const attr = opt.attr || ((how) => `data-nso="${how}"`), can = opt.can || {};
    const bs = ORDERS.map(([how, label, key]) => `<button type="button" class="nx-ord-b" ${attr(how)} title="${esc(label)} (${esc(key)})" aria-label="${esc(label)}"${can[how] === false ? " disabled" : ""}>${orderIcon(how)}</button>`).join("");
    const box = `<div class="nx-ord" role="group" aria-label="배치 순서">${bs}</div>`;
    return opt.bare ? box : `<label>${esc(opt.label || "순서")}</label>${box}`;
  }
  // ---------------------------------------------------------------- 선 모양 · 화살촉(0.26.62 - 세 편집기 같은 그림 단추 · 풍선말 · 값 · 기능 찾기 lineDash · arrowHeads)
  //   선 모양 = 선 · 닫힌 도형 테두리(공용 모형 line.dash - 슬라이드 선 dash · 도형 strokeDash) · 화살촉 = 선 · 화살표(arrowStart · arrowEnd {type, size})
  /** 선 모양 그림(28×10 · 인라인 SVG · currentColor) - 굵기 2 의 가로선에 그 무늬 · none = 흐린 선 위 빗금 */
  function dashIcon(v) {
    const body = v === "none" ? '<path d="M2 5h24" style="stroke:currentColor" stroke-opacity=".25" stroke-width="2"/><path d="M10 9.2L18 .8" style="stroke:currentColor" stroke-width="1.3"/>'
      : `<path d="M2 5h24" style="stroke:currentColor" stroke-width="2"${(DASH_PAT[v] || []).length ? ` stroke-dasharray="${DASH_PAT[v].map((k) => k * 2).join(" ")}"` : ""}/>`;
    return `<svg class="nx-dash-i" viewBox="0 0 28 10" width="28" height="10" aria-hidden="true" focusable="false">${body}</svg>`;
  }
  /** 화살촉 그림(28×12) - 오른쪽 끝(end)에 그 종류 · start 는 좌우를 뒤집어 왼쪽 끝 · size 를 주면 그 크기(없으면 보통) */
  function arrowIcon(type, end, size) {
    const L = { sm: 4.5, med: 6.5, lg: 9 }[size] || 6.5, t = 25, b = t - L, hw = L / 2, F = 'style="fill:currentColor;stroke:none"';
    const mk = { triangle: `<path d="M${t} 6L${b} ${6 - hw}V${6 + hw}z" ${F}/>`, stealth: `<path d="M${t} 6L${b} ${6 - hw}L${b + L * 0.4} 6L${b} ${6 + hw}z" ${F}/>`,
      arrow: `<path d="M${b} ${6 - hw}L${t} 6L${b} ${6 + hw}" fill="none" style="stroke:currentColor" stroke-width="1.4" stroke-linejoin="miter"/>`,
      diamond: `<path d="M${t} 6L${t - L / 2} ${6 - hw}L${b} 6L${t - L / 2} ${6 + hw}z" ${F}/>`, oval: `<ellipse cx="${t - L / 2}" cy="6" rx="${L / 2}" ry="${hw}" ${F}/>` }[type] || "";
    const cut = type === "triangle" || type === "stealth" ? b + 1 : type === "diamond" || type === "oval" ? b + 0.5 : t;
    const body = `<path d="M3 6H${cut}" style="stroke:currentColor" stroke-width="1.4"/>${mk}`;
    return `<svg class="nx-arw-i" viewBox="0 0 28 12" width="28" height="12" aria-hidden="true" focusable="false">${end === "start" ? `<g transform="matrix(-1 0 0 1 28 0)">${body}</g>` : body}</svg>`;
  }
  /** 선 모양 한 줄(그림 단추 - data-ns="dash" data-v=값 · 켜짐 class "on" · 풍선말 = 이름) - 닫힌 도형은 맨 앞에 '없음'(선 없음).
   *  opt: mixed(여러 개 값이 다름 - 켜진 단추 없음) · label(이름표 - 기본 "선") · bare(이름표 없이 단추 묶음만) · disabled · key(data-ns - 기본 "dash" · 그림 테두리 "bdash") · group(묶음 aria-label - 기본 "선 모양") */
  function dashRow(o, opt = {}) {
    const x = o || {}, ln = lineOf(x), now = opt.mixed ? "\u0000" : ln === null ? "none" : ln.dash === "sysDot" ? "dot" : ln.dash || "solid", off = opt.disabled ? " disabled" : "", key = opt.key || "dash";
    const list = [...(isLine(x) ? [] : [["none", "없음"]]), ...DASH_LIST];
    const bs = list.map(([v, l]) => `<button type="button" data-ns="${key}" data-v="${v}" class="${now === v ? "on" : ""}" title="${esc(l)}" aria-label="${esc(l)}" aria-pressed="${now === v ? "true" : "false"}"${off}>${dashIcon(v)}</button>`).join("");
    const box = `<div class="nx-dash" role="group" aria-label="${esc(opt.group || "선 모양")}">${bs}</div>`;
    return opt.bare ? box : `<label>${esc(opt.label || "선")}</label>${box}`;
  }
  /** 화살촉 칸(선 · 화살표만 - 그 밖은 "") - 끝마다 한 줄: 이름(시작 · 끝) + 종류 단추 6(data-ns="arrowStart.type" | "arrowEnd.type") + 크기 단추 3(…size · 없음이면 끔).
   *  값 = arrowOf(지금 그려지는 것 - 옛 head 끝은 삼각 · 크게) · opt: label(기본 "화살촉") · disabled */
  function arrowRow(o, opt = {}) {
    if (!o || !isLine(o)) return "";
    const off = opt.disabled ? " disabled" : "";
    const end = (e, name) => {
      const a = arrowOf(o, e) || { type: "none", size: "med" }, key = e === "start" ? "arrowStart" : "arrowEnd", none = a.type === "none";
      const b = (part, v, l, svg, dis) => { const on = a[part] === v && !(part === "size" && none), tip = esc(name + " 화살촉 · " + l);
        return `<button type="button" class="nx-ord-b nx-arw-b${on ? " on" : ""}" data-ns="${key}.${part}" data-v="${v}" title="${tip}" aria-label="${tip}" aria-pressed="${on ? "true" : "false"}"${dis || off}>${svg}</button>`; };
      return `<div class="nx-arw-end" data-end="${e}"><span class="nx-arw-l">${esc(name)}</span><span class="nx-ord">${ARROW_LIST.map(([v, l]) => b("type", v, l, arrowIcon(v, e))).join("")}</span>`
        + `<span class="nx-ord">${ARROW_SIZE_LIST.map(([v, l]) => b("size", v, "크기 · " + l, arrowIcon(none ? "triangle" : a.type, e, v), none ? " disabled" : "")).join("")}</span></div>`;
    };
    return `<label>${esc(opt.label || "화살촉")}</label><div class="nx-arrow" role="group" aria-label="화살촉">${end("start", "시작")}${end("end", "끝")}</div>`;
  }
  // ---------------------------------------------------------------- 그림 톤 · 효과(0.26.63 - 세 편집기 같은 그림 단추 · 풍선말 · 값 · 기능 찾기 picTone · objEffect)
  //   톤 = 그림 tone · 효과 = 그림 effect(여섯) · 도형 effect(빛 · 부드러운 가장자리) + effectLevel · effectColor · (그림 액자) frameColor · frameWidth - 슬라이드와 같은 필드 · 값
  /** 톤 그림(22×14 · 작은 풍경 - 하늘 · 해 · 산) - 원본 색 · 흑백 · 흐리게(blur) · 어둡게 · 세피아 색으로 그 뜻을 보인다 */
  function toneIcon(v) {
    const P = { "": ["#9ccbf5", "#ffc23d", "#3f9a5b"], gray: ["#d2d2d2", "#ececec", "#707070"], blur: ["#9ccbf5", "#ffc23d", "#3f9a5b"], dim: ["#4a6580", "#806322", "#1f4d2e"], sepia: ["#e6d3ae", "#f3e4c3", "#7b5a32"] }[v] || ["#ccc", "#eee", "#888"];
    const g = `<rect x="1" y="1" width="20" height="12" rx="1.5" fill="${P[0]}"/><circle cx="15.5" cy="4.6" r="2" fill="${P[1]}"/><path d="M1 13L7.5 5.5L12 10.5L14.5 8L21 13z" fill="${P[2]}"/>`;
    return `<svg class="nx-tone-i" viewBox="0 0 22 14" width="22" height="14" aria-hidden="true" focusable="false">${v === "blur" ? `<g style="filter:blur(.8px)">${g}</g>` : g}<rect x="1" y="1" width="20" height="12" rx="1.5" fill="none" style="stroke:currentColor" stroke-opacity=".45"/></svg>`;
  }
  /** 효과 그림(22×14) - 없음 = 빗금 · 둥근 모서리 · 원 · 부드러운 가장자리(가장자리가 옅다) · 액자(굵은 테두리) · 빛(바깥 번짐) */
  function fxIcon(v) {
    const F = 'style="fill:currentColor"', S = 'fill="none" style="stroke:currentColor"';
    const body = {
      "": `<rect x="5" y="2" width="12" height="10" ${S} stroke-opacity=".3" stroke-width="1.2"/><path d="M7 13L15 1" ${S} stroke-width="1.3"/>`,
      round: `<rect x="4" y="1.5" width="14" height="11" rx="4" ${F} fill-opacity=".35"/><rect x="4" y="1.5" width="14" height="11" rx="4" ${S} stroke-width="1.2"/>`,
      circle: `<ellipse cx="11" cy="7" rx="7" ry="5.5" ${F} fill-opacity=".35"/><ellipse cx="11" cy="7" rx="7" ry="5.5" ${S} stroke-width="1.2"/>`,
      softEdge: `<rect x="3" y="1" width="16" height="12" rx="1" ${F} fill-opacity=".12"/><rect x="5" y="2.5" width="12" height="9" rx="1" ${F} fill-opacity=".25"/><rect x="7" y="4" width="8" height="6" ${F} fill-opacity=".6"/>`,
      frame: `<rect x="3.5" y="1.5" width="15" height="11" ${S} stroke-width="2.6"/><rect x="6" y="4" width="10" height="6" ${F} fill-opacity=".35"/>`,
      glow: `<rect x="2.5" y="1" width="17" height="12" rx="3" ${S} stroke-opacity=".3" stroke-width="2.2"/><rect x="6" y="3.5" width="10" height="7" ${F} fill-opacity=".55"/>`,
    }[v] || "";
    return `<svg class="nx-fx-i" viewBox="0 0 22 14" width="22" height="14" aria-hidden="true" focusable="false">${body}</svg>`;
  }
  /** 그림 단추 묶음(톤 · 효과 공용) - 슬라이드(opt.attr "k")는 전의 꼴 그대로 <span class="seg" data-k=키> + <button data-v> (studio.js setProp 이 받는다) ·
   *  페이지 · 시트는 <div class=cls> + <button data-ns=키 data-v>(NexaShape.bind 가 받는다). now = 켜진 값("\u0000" = 섞임 - 켜짐 없음) */
  function picBtns(key, list, now, icon, cls, aria, opt) {
    const k = opt.attr === "k", off = opt.disabled ? " disabled" : "";
    const bs = list.map(([v, l]) => { const on = now === v; return `<button type="button"${k ? "" : ` data-ns="${key}"`} data-v="${esc(v)}" class="${on ? "on" : ""}" title="${esc(l)}" aria-label="${esc(l)}" aria-pressed="${on ? "true" : "false"}"${off}>${icon(v)}</button>`; }).join("");
    return k ? `<span class="seg ${cls}" data-k="${key}" role="group" aria-label="${esc(aria)}">${bs}</span>` : `<div class="${cls}" role="group" aria-label="${esc(aria)}">${bs}</div>`;
  }
  /** 그림 톤 한 줄(그림 단추 5 - 원본 · 흑백 · 흐리게 · 어둡게 · 세피아 · 풍선말 = 이름) - opt: attr "k"(슬라이드 꼴 · 줄째 <div class="row">) · mixed · mixTag(섞임 표시 글) · disabled */
  function toneRow(o, opt = {}) {
    const now = opt.mixed ? "\u0000" : TONES.includes(o && o.tone) ? o.tone : "";
    const lab = `<label>톤${opt.mixTag || ""}</label>`, box = picBtns("tone", TONE_LIST, now, toneIcon, "nx-tone", "그림 톤", opt);
    return opt.attr === "k" ? `<div class="row">${lab}${box}</div>` : lab + box;
  }
  /** 효과 칸 - 효과 단추(그림 여섯 · 도형 셋 - opt.kind "image" | "shape") + 효과 세기(약 · 중 · 강 - 세기가 있는 효과일 때) ·
   *  페이지 · 시트(opt.attr 없음)는 더해서 빛 색(빛일 때 · data-ns-more="effectColor") · 액자 색 · 액자 굵기(pt)(그림 액자일 때 - data-ns-more="frameColor" · data-ns="frameWidth").
   *  슬라이드(opt.attr "k")는 효과 · 세기 줄만(색 · 두께 칸은 슬라이드 고유 colorRow · data-k 그대로) - 세기 줄 = <div class="row"><label>효과 세기</label><span class="seg" data-k="effectLevel"> */
  function effectRow(o, opt = {}) {
    const x = o || {}, img = opt.kind !== "shape", list = (img ? EFFECT_ALL : SHAPE_EFFECT_LIST).map(([v, l]) => [v, FX_TIP[v] || l]), vals = list.map(([v]) => v);  // 풍선말 = 이름(원은 도형 이름 '원'과 구별되는 FX_TIP)
    const e = vals.includes(x.effect) ? x.effect : "", now = opt.mixed ? "\u0000" : e, k = opt.attr === "k";
    const lab = `<label>효과${opt.mixTag || ""}</label>`, box = picBtns("effect", list, now, fxIcon, "nx-fx", "효과", opt);
    let h = k ? `<div class="row">${lab}${box}</div>` : lab + box;
    if (e && LEVELED.includes(e) && !opt.mixed) {
      const lv = String(Math.max(1, Math.min(3, +x.effectLevel || 2))), LV = [["1", "약"], ["2", "중"], ["3", "강"]];
      const lb = (v, l) => `${k ? "" : `type="button" data-ns="effectLevel" `}data-v="${v}" class="${v === lv ? "on" : ""}" title="효과 세기 · ${l}" aria-pressed="${v === lv ? "true" : "false"}"`;  // 세 편집기 같은 풍선말 · 눌림 표시(0.26.63)
      h += k ? `<div class="row"><label>효과 세기</label><span class="seg" data-k="effectLevel">${LV.map(([v, l]) => `<button ${lb(v, l)}>${l}</button>`).join("")}</span></div>`
        : `<label>효과 세기</label><div class="pseg">${LV.map(([v, l]) => `<button ${lb(v, l)}>${l}</button>`).join("")}</div>`;
    }
    if (k || opt.mixed) return h;
    const sw = (c, title, key) => `<div class="pseg"><button type="button" data-ns-more="${key}" data-now="${esc(c || "")}" title="${esc(title)}"><i style="display:inline-block;width:10px;height:10px;border:1px solid #999;vertical-align:-1px;background:${HEX6.test(c || "") ? esc(c) : key === "frameColor" ? "#fff" : esc(root.NexaPage && root.NexaPage.GLOW_DEF || "#C8553D")}"></i> 색…</button></div>`;
    if (e === "glow") h += `<label>빛 색</label>${sw(x.effectColor, "빛 색 고르기", "effectColor")}`;
    if (e === "frame" && img) {
      h += `<label>액자 색</label>${sw(x.frameColor, "액자 색 고르기", "frameColor")}`;
      h += `<label>액자 굵기(pt)</label><input type="number" data-ns="frameWidth" step="0.25" min="0.75" max="30" value="${typeof x.frameWidth === "number" ? lwPt(x.frameWidth) : ""}" placeholder="수준 기본" title="액자 두께(pt) - 비우면 수준(약 2.25 · 중 4.5 · 강 7.5)">`;
    }
    return h;
  }
  /** 화면 사이 공용 모형(NexaClip portable)에 싣는 톤 · 효과 필드 - kind "image"(톤 · 효과 여섯 · 액자 색 · 두께) | "shape"(빛 · 부드러운 가장자리) · 색은 #RRGGBB 만(토큰은 부르는 쪽이 푼다) ·
   *  받는 쪽도 같은 함수로 거른다(모르는 값은 버린다) · 없으면 {} */
  function fxPortable(o, kind) {
    const r = {}; if (!o) return r;
    const img = kind === "image", e = o.effect;
    if (img && TONES.includes(o.tone)) r.tone = o.tone;
    if (img ? EFFECTS.includes(e) : SHAPE_EFFECTS.includes(e)) {
      r.effect = e;
      if (LEVELED.includes(e) && [1, 2, 3].includes(o.effectLevel)) r.effectLevel = o.effectLevel;
      if (e === "glow" && HEX6.test(o.effectColor || "")) r.effectColor = o.effectColor;
      if (e === "frame" && img && HEX6.test(o.frameColor || "")) r.frameColor = o.frameColor;
      if (e === "frame" && img && typeof o.frameWidth === "number" && o.frameWidth > 0 && o.frameWidth <= 40) r.frameWidth = o.frameWidth;
    }
    return r;
  }
  /** 톤 · 효과 칸에 초점(기능 찾기 '그림 톤…' · '효과…') - which = "tone" | "effect" · 칸이 있으면 true */
  function fxFocus(host, which) {
    const b = host && host.querySelector && host.querySelector(which === "tone" ? ".nx-tone button:not([disabled])" : ".nx-fx button:not([disabled])"); if (!b) return false;
    if (b.scrollIntoView) b.scrollIntoView({ block: "nearest" });
    b.focus();
    return true;
  }
  /** 기능 찾기 등록 2개(id picTone '그림 톤…' · objEffect '효과…' - 세 편집기 같은 id · 이름) - opt: nTone(고른 그림 수 - 잠긴 것 뺌) · nFx(효과를 줄 수 있는 고른 그림 · 닫힌 도형 수 - 잠긴 것 뺌) ·
   *  run(which: "tone" | "effect") = 속성 탭을 열고 fxFocus · group */
  function fxCommands(opt = {}) {
    const nt = opt.nTone || 0, nf = opt.nFx || 0;
    return [{ id: "picTone", label: "그림 톤…", group: opt.group || "개체", kw: "tone grayscale sepia blur dim picture 톤 흑백 세피아 흐리게 어둡게 그림", disabled: !nt, why: nt ? "" : "그림(잠기지 않은 것)을 고른 뒤 쓸 수 있습니다", run: () => opt.run && opt.run("tone") },
      { id: "objEffect", label: "효과…", group: opt.group || "개체", kw: "effect glow soft edge frame round circle 효과 빛 글로우 부드러운 가장자리 액자 둥근 원", disabled: !nf, why: nf ? "" : "그림이나 도형(잠기지 않은 것)을 고른 뒤 쓸 수 있습니다", run: () => opt.run && opt.run("effect") }];
  }
  /** 선 모양 · 화살촉 칸에 초점(기능 찾기 '선 모양…' · '화살촉…') - which = "dash" | "arrow" · 칸이 있으면 true */
  function lineFocus(host, which) {
    const b = host && host.querySelector && host.querySelector(which === "arrow" ? ".nx-arrow button:not([disabled])" : ".nx-dash button:not([disabled])"); if (!b) return false;
    if (b.scrollIntoView) b.scrollIntoView({ block: "nearest" });
    b.focus();
    return true;
  }
  /** 기능 찾기 등록 2개(id lineDash '선 모양…' · arrowHeads '화살촉…' - 세 편집기 같은 id · 이름) - opt: nDash(선 모양을 바꿀 수 있는 고른 개체 수 - 잠긴 것 · 그림 · 표 뺌) ·
   *  nArrow(고른 선 · 화살표 수 - 잠긴 것 뺌) · run(which: "dash" | "arrow") = 속성 탭을 열고 lineFocus · group */
  function lineCommands(opt = {}) {
    const nd = opt.nDash || 0, na = opt.nArrow || 0;
    return [{ id: "lineDash", label: "선 모양…", group: opt.group || "개체", kw: "dash line style 선 모양 실선 파선 점선 테두리", disabled: !nd, why: nd ? "" : "선이나 도형(잠기지 않은 것)을 고른 뒤 쓸 수 있습니다", run: () => opt.run && opt.run("dash") },
      { id: "arrowHeads", label: "화살촉…", group: opt.group || "개체", kw: "arrowhead arrow head 화살촉 화살표 머리 끝 시작", disabled: !na, why: na ? "" : "선이나 화살표(잠기지 않은 것)를 고른 뒤 쓸 수 있습니다", run: () => opt.run && opt.run("arrow") }];
  }
  /** 순서 단추를 쓸 수 있나 - on[i] = i 번째(뒤쪽이 위)가 옮길 것인가 → { front, fwd, bwd, back }(NexaObjects.reorder 가 바꾸는 것이 있으면 true) */
  function orderCan(on) {
    const ro = root.NexaObjects && root.NexaObjects.reorder, any = Array.isArray(on) && on.some(Boolean), out = {};
    for (const [how] of ORDERS) out[how] = any && (!ro || !!ro(on, how));  // 공용 계산이 없으면(노드 시험) 고른 것이 있을 때 모두 쓸 수 있음
    return out;
  }

  // ---------------------------------------------------------------- 맞춤 · 간격 같게(0.26.57 - 세 편집기 속성 패널 · 메뉴 '맞춤 ›' · 기능 찾기가 같은 그림 · 문구 · 규칙)
  //   계산 · 쓸 수 있나는 NexaObjects.alignPlan · alignWhy(하나 = 틀 기준 · 둘 이상 = 둘레 상자 · 간격 = 셋 이상 - 토글 '슬라이드에 맞춤'이면 둘 이상도 틀에)
  /** [값, 단추 이름(풍선말 · 메뉴), 기능 찾기 이름('맞춤: …')] - 맞춤 6 + 간격 2 */
  const ALIGNS = [["l", "왼쪽 맞춤", "왼쪽"], ["c", "가로 가운데 맞춤", "가로 가운데"], ["r", "오른쪽 맞춤", "오른쪽"], ["t", "위쪽 맞춤", "위쪽"], ["m", "세로 가운데 맞춤", "세로 가운데"], ["b", "아래쪽 맞춤", "아래쪽"],
    ["dx", "가로 간격 같게", "가로 간격 같게"], ["dy", "세로 간격 같게", "세로 간격 같게"]];
  /** 맞춤 그림(16px · 인라인 SVG · currentColor) - 기준선 하나와 길이가 다른 막대 둘(PowerPoint 정렬 그림과 같은 뜻) · 간격은 양 끝 선 사이에 고르게 놓인 막대 */
  function alignIcon(how) {
    const R = (x, y, w, h) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx=".6" style="fill:currentColor;fill-opacity:.3;stroke:currentColor" stroke-width="1"/>`;
    const V = (x) => `<path d="M${x} 1v14" style="stroke:currentColor" stroke-width="1.4"/>`, H = (y) => `<path d="M1 ${y}h14" style="stroke:currentColor" stroke-width="1.4"/>`;
    const body = { l: V(1.7) + R(3.5, 3, 10, 3.5) + R(3.5, 9.5, 6, 3.5), c: V(8) + R(3, 3, 10, 3.5) + R(5, 9.5, 6, 3.5), r: V(14.3) + R(2.5, 3, 10, 3.5) + R(6.5, 9.5, 6, 3.5),
      t: H(1.7) + R(3, 3.5, 3.5, 10) + R(9.5, 3.5, 3.5, 6), m: H(8) + R(3, 3, 3.5, 10) + R(9.5, 5, 3.5, 6), b: H(14.3) + R(3, 2.5, 3.5, 10) + R(9.5, 6.5, 3.5, 6),
      dx: V(1) + V(15) + R(3.5, 4, 3, 8) + R(9.5, 2.5, 3, 11), dy: H(1) + H(15) + R(4, 3.5, 8, 3) + R(2.5, 9.5, 11, 3) }[how] || "";
    return `<svg class="nx-al-i" viewBox="0 0 16 16" width="16" height="16" aria-hidden="true" focusable="false">${body}</svg>`;
  }
  /** '슬라이드에 맞춤'(페이지 '쪽에 맞춤') 토글 기억 - 이 브라우저 · 편집기별(문서에 저장하지 않는다 · 기본 끔) */
  const ALIGN_TO_LS = "nexa-alignTo:", ALIGN_TO_TIP = "켜면 둘 이상 고른 것도 슬라이드(쪽 본문)를 기준으로 맞추고, 간격은 양 끝까지 고르게 놓습니다";
  function alignTo(ed) { try { return !!root.localStorage && root.localStorage.getItem(ALIGN_TO_LS + ed) === "1"; } catch (e) { return false; } }
  function setAlignTo(ed, on) { try { if (root.localStorage) { if (on) root.localStorage.setItem(ALIGN_TO_LS + ed, "1"); else root.localStorage.removeItem(ALIGN_TO_LS + ed); } } catch (e) { /* 저장소를 못 씀 - 이번만 */ } }
  /** 쓸 수 있나 → "" | 까닭(공용 계산 NexaObjects.alignWhy - 없으면(노드 시험) 같은 규칙을 여기서) */
  function alignWhyOf(n, how, opt) {
    const O = root.NexaObjects; if (O && O.alignWhy) return O.alignWhy(n, how, opt);
    if (!(n > 0)) return "맞출 개체를 고른 뒤 쓸 수 있습니다";
    if (how === "dx" || how === "dy") return n >= 3 || (opt.frame && opt.toFrame && n >= 2) ? "" : opt.frame && opt.toFrame ? "둘 이상 고른 뒤 쓸 수 있습니다" : "셋 이상 고른 뒤 쓸 수 있습니다";
    return n >= 2 || opt.frame ? "" : "둘 이상 고른 뒤 쓸 수 있습니다";
  }
  const alignOpt = (opt) => ({ frame: !!opt.frame, toFrame: !!opt.frame && (opt.n || 0) > 1 && !!opt.toFrame });
  /** 맞춤 한 줄(.pp 의 이름표 '맞춤' + 단추 8개 · 좁으면 두 줄) - 속성 패널의 '순서' 줄 바로 아래(하나 · 여럿 고름 둘 다).
   *  opt: n = 맞출 개체 수(잠긴 것 · 선 뺀 수) · frame = 틀이 있는 화면(슬라이드 · 페이지 - 시트는 없음) · toFrame = 토글 상태 · toLabel = 토글 글('슬라이드에 맞춤' · '쪽에 맞춤') ·
   *  ed = 편집기 이름(토글 기억 키) · attr(how) → 단추에 더할 화면 속성(기본 data-nal="how" · 슬라이드 data-alg · 페이지 data-po-al) · label · bare(이름표 없이) */
  function alignRow(opt = {}) {
    const attr = opt.attr || ((how) => `data-nal="${how}"`), n = opt.n || 0, ao = alignOpt(opt);
    const btn = ([how, label]) => { const why = alignWhyOf(n, how, ao); return `<button type="button" class="nx-ord-b nx-al-b" ${attr(how)} data-nal-how="${how}" title="${esc(why ? `${label} - ${why}` : label)}" aria-label="${esc(label)}"${why ? " disabled" : ""}>${alignIcon(how)}</button>`; };
    const to = opt.frame && n > 1 ? `<label class="nx-al-to" title="${esc(ALIGN_TO_TIP)}"><input type="checkbox" data-nal-to="${esc(opt.ed || "")}"${ao.toFrame ? " checked" : ""}> ${esc(opt.toLabel || "슬라이드에 맞춤")}</label>` : "";
    const box = `<div class="nx-al" role="group" aria-label="맞춤" data-nal-n="${n}" data-nal-frame="${opt.frame ? 1 : 0}"><span class="nx-ord">${ALIGNS.slice(0, 6).map(btn).join("")}</span><span class="nx-ord">${ALIGNS.slice(6).map(btn).join("")}</span>${to}</div>`;
    return opt.bare ? box : `<label>${esc(opt.label || "맞춤")}</label>${box}`;
  }
  /** 메뉴 '맞춤 ›' 의 항목(같은 그림 + 글) - opt 는 alignRow 와 같다 + run(how) · toFrame 토글 항목(틀이 있고 둘 이상일 때) */
  function alignItems(opt = {}) {
    const n = opt.n || 0, ao = alignOpt(opt), it = ALIGNS.map(([how, label]) => ({ svg: alignIcon(how), label, disabled: !!alignWhyOf(n, how, ao), act: () => opt.run && opt.run(how) }));
    it.splice(6, 0, "-");
    if (opt.frame && n > 1) it.push("-", { label: opt.toLabel || "슬라이드에 맞춤", on: ao.toFrame, act: () => setAlignTo(opt.ed || "", !ao.toFrame) });
    return it;
  }
  /** 개체 메뉴의 묶음 항목 { label: "맞춤", sub } - NexaShape.menu 의 a.align 으로 넘긴다(순서 항목 바로 뒤) */
  const alignMenu = (opt = {}) => ({ label: "맞춤", sub: alignItems(opt) });
  /** 기능 찾기 등록 8개(id align:<how> · '맞춤: 왼쪽' 식 · 못 쓰면 disabled + why) - opt 는 alignItems 와 같다 + group */
  function alignCommands(opt = {}) {
    const n = opt.n || 0, ao = alignOpt(opt);
    return ALIGNS.map(([how, label, short]) => { const why = alignWhyOf(n, how, ao); return { id: "align:" + how, label: "맞춤: " + short, group: opt.group || "동작", kw: `align 정렬 맞춤 distribute 간격 ${label}`, disabled: !!why, why, run: () => opt.run && opt.run(how) }; });
  }
  // 토글 '슬라이드에 맞춤' - 바꾸면 기억하고 같은 줄의 단추(간격 같게의 둘 이상 등)를 바로 다시 판정한다(패널을 다시 그리지 않아도).
  //   document 의 capture 단계 = 편집기 패널의 change 처리기(bubble · 패널을 다시 그릴 수 있다)보다 늘 먼저 - 다시 그린 마크업이 새 값(alignTo)을 읽는다(듣개를 건 차례와 무관)
  if (root.document && root.document.addEventListener) root.document.addEventListener("change", (e) => {
    const t = e.target; if (!t || !t.matches || !t.matches("input[data-nal-to]")) return;
    setAlignTo(t.dataset.nalTo || "", t.checked);
    const box = t.closest(".nx-al"); if (!box) return;
    const n = +box.dataset.nalN || 0, ao = { frame: box.dataset.nalFrame === "1", toFrame: t.checked };
    for (const b of box.querySelectorAll("button[data-nal-how]")) { const a = ALIGNS.find((x) => x[0] === b.dataset.nalHow); if (!a) continue; const why = alignWhyOf(n, a[0], ao); b.disabled = !!why; b.title = why ? `${a[1]} - ${why}` : a[1]; }
  }, true);

  // ---------------------------------------------------------------- 개체 잠금(0.26.58 - 세 편집기 같은 필드 locked: true · 같은 단추 · 같은 메뉴 항목 · 같은 기능 찾기)
  //   잠긴 개체: 고르기 · 복사 · 복제는 된다 / 옮기기 · 크기 · 회전 · 지우기 · 잘라내기 · 순서 · 맞춤 · 속성 칸 고치기는 막는다(슬라이드 el.locked 와 같은 규칙).
  //   필드가 없으면 안 잠김(기존 문서 그대로) · 내보내기에는 나가지 않는다(필드만 저장). 시트 칸 보호의 unlock 과는 다른 것(개체 필드)
  const LOCK_TIP = "잠금 - 옮기기·크기·지우기를 막음";
  /** 자물쇠 그림(16px · 인라인 SVG · currentColor) - on = 닫힌 자물쇠(속이 찬 몸통) · off = 고리가 열린 자물쇠 */
  function lockIcon(on) {
    const arc = on ? "M5.2 7V5.2a2.8 2.8 0 0 1 5.6 0V7" : "M5.2 7V5.2a2.8 2.8 0 0 1 5.4-1";
    return `<svg class="nx-lock-i" viewBox="0 0 16 16" width="16" height="16" aria-hidden="true" focusable="false"><path d="${arc}" fill="none" style="stroke:currentColor" stroke-width="1.5" stroke-linecap="round"/>`
      + `<rect x="3" y="7" width="10" height="7.5" rx="1.6" style="fill:${on ? "currentColor" : "none"};stroke:currentColor" stroke-width="1.5"/></svg>`;
  }
  /** 속성 패널 머리(종류 · 이름 줄) 오른쪽의 자물쇠 토글 단추 - 눌림 = 잠김(aria-pressed) · 선택자 [data-nx-lockb] · opt: attr(더할 화면 속성 글) · title */
  function lockBtn(on, opt = {}) {
    return `<button type="button" class="nx-lockb${on ? " on" : ""}" data-nx-lockb="1"${opt.attr ? " " + opt.attr : ""} title="${esc(opt.title || LOCK_TIP)}" aria-label="잠금" aria-pressed="${on ? "true" : "false"}">${lockIcon(!!on)}</button>`;
  }
  /** 메뉴 항목(잠금 / 잠금 풀기) - NexaShape.menu 의 a.lock 이 지우기 바로 뒤에 넣는다 */
  const lockItem = (on, act) => ({ svg: lockIcon(!on), label: on ? "잠금 풀기" : "잠금", act });
  /** 잠긴 개체의 속성 칸을 끈다 - host 안의 input · select · textarea · button 가운데 자물쇠 단추([data-nx-lockb]) · 복사([data-copy]) · [data-nx-keep] 만 남긴다. 끈 수 */
  function lockPanel(host, on) {
    if (!host || !host.querySelectorAll) return 0;
    if (host.classList) host.classList.toggle("nx-lockedp", !!on);  // 다시 쓰는 판(슬라이드 서식 줄)은 풀릴 때 표시도 지운다
    if (!on) return 0;
    let n = 0;
    for (const c of host.querySelectorAll("input, select, textarea, button")) {
      if (c.matches && c.matches("[data-nx-lockb], [data-copy], [data-nx-keep]")) continue;
      if (!c.disabled) { c.disabled = true; n++; }
    }
    return n;
  }
  /** 화면 고유 메뉴 항목(a.extra)을 잠긴 개체에 맞춘다 - 바꾸는 항목은 끄고 keep: true(요청 메모 · 새 탭에서 열기 등)만 그대로 */
  const lockExtra = (items, on) => (on ? (items || []).map((x) => (x && typeof x === "object" && !x.h && (x.act || x.sub) && !x.keep ? { ...x, disabled: true } : x)) : items || []);
  /** 기능 찾기 등록(id lock - 이름은 지금 상태로 '잠금' | '잠금 풀기') - opt: n(고른 개체 수) · on(모두 잠김) · run() · group */
  function lockCommand(opt = {}) {
    const n = opt.n || 0;
    return { id: "lock", label: opt.on ? "잠금 풀기" : "잠금", group: opt.group || "개체", kw: "lock unlock 잠금 잠그기 고정 풀기 잠금 풀기", disabled: !n, why: n ? "" : "개체를 고른 뒤 쓸 수 있습니다", run: () => opt.run && opt.run() };
  }

  // ---------------------------------------------------------------- 개체 링크(0.26.61 - 세 편집기 같은 필드 link(글) · 같은 칸 · 같은 거르기 · 같은 기능 찾기 id objLink)
  //   값 = 주소 "https://…" · "http://…" · "mailto:…"(새 창 · noopener) 또는 문서 안 "#대상"(슬라이드 #3 · #슬라이드 id / 페이지 #책갈피 · #제목 문단 id / 시트 #탭!A1 · #A1 -
  //   그 화면의 글자 · 칸 링크와 같은 표기). 그 밖(javascript: · data: · 파일 경로 등)은 저장도 열기도 하지 않는다. "www.…" 은 https:// 를 붙인다.
  //   선 · 화살표 · 차트(페이지 · 시트)에는 없다(canLink). 슬라이드의 시트 연결(link 객체 {deck, tab, range})은 링크가 아니다 - 칸 대신 알림 글.
  //   편집 중에는 개체를 눌러도 고르기만 - Ctrl+누르기(linkClick) 또는 칸의 [열기]로 연다(슬라이드 · 시트 칸 링크와 같은 규칙). 발표 화면(슬라이드)은 그냥 누르기
  const LINK_MAX = 2000;
  const LINK_TIP = "누르면 이동하는 주소 - 편집 중에는 Ctrl+클릭 또는 [열기]로 엽니다";
  const LINK_BAD = "http(s):// · mailto: 로 시작하는 주소나 #대상만 걸 수 있습니다";
  /** 링크 값 거르기 → 깨끗한 글 | ""(빈 값 · 못 쓰는 값). 글이 아니면 "" */
  function linkSafe(v) {
    if (typeof v !== "string") return "";
    let t = v.trim();
    if (!t || t.length > LINK_MAX || /[\u0000-\u001f\u007f]/.test(t)) return "";
    if (t[0] === "#") return t.length > 1 ? t : "";
    if (/^www\.\S/i.test(t)) t = "https://" + t;
    return /^(https?:|mailto:)\S/i.test(t) ? t : "";
  }
  /** 입력한 링크를 받지 않는 까닭 | ""(받음 · 빈 값 = 지우기) - 못 쓰는 꼴 = LINK_BAD · 거른 값을 화면의 check(값) 에 넘겨 없는 대상이면 그 까닭(세 편집기 같은 길 - bindLink · 슬라이드 서식 줄 메뉴) */
  function linkWhy(v, check) {
    const raw = typeof v === "string" ? v.trim() : "", t = linkSafe(raw);
    if (!raw) return "";
    if (!t) return LINK_BAD;
    return check ? check(t) || "" : "";
  }
  /** 링크 종류 - "url"(주소) | "inner"(문서 안 #…) | ""(없음 · 못 쓰는 값) */
  const linkKind = (v) => { const t = linkSafe(v); return !t ? "" : t[0] === "#" ? "inner" : "url"; };
  /** 링크를 걸 수 있는 개체인가 - 선 · 화살표(페이지 · 시트 shape · 슬라이드 type) · 차트가 아닌 것(잠긴 것은 칸이 꺼진다 - lockPanel) */
  const canLink = (o) => !!o && !isLine(o) && !["chart", "line", "arrow", "curve"].includes(o.type);
  /** 링크를 넣은 새 개체(순수 함수) - 빈 값 = 키 삭제 · 못 쓰는 값이면 null(부르는 쪽이 LINK_BAD 를 알린다) · 바뀌는 것이 없거나 시트 연결(link 객체)이면 o 그대로 */
  function setLink(o, v) {
    if (!o || (o.link && typeof o.link === "object")) return o;
    const raw = typeof v === "string" ? v.trim() : "", t = linkSafe(raw);
    if (raw && !t) return null;
    if ((typeof o.link === "string" ? o.link : "") === t) return o;
    const y = { ...o }; if (t) y.link = t; else delete y.link;
    return y;
  }
  /** 링크 풍선말 - 문서 안이면 '로 이동' · 주소면 '열기'(슬라이드 편집 화면과 같은 글) */
  const linkTip = (v) => (String(v || "")[0] === "#" ? `Ctrl+클릭 = ${v} 로 이동` : `Ctrl+클릭 = ${v} 열기`);
  /** 링크 칸(.pp 의 이름표 + 글 칸 + [열기]) - 선택자 input[data-nx-link] · button[data-nx-linkopen](잠겨도 켜 둔다 - data-nx-keep · 링크가 없으면 끔).
   *  opt: attr(글 칸에 더할 화면 속성 - 슬라이드 data-k="link") · placeholder · title · label · bare(이름표 없이) · disabled */
  function linkRow(o, opt = {}) {
    const x = o || {}, lab = opt.bare ? "" : `<label>${esc(opt.label || "링크")}</label>`;
    if (x.link && typeof x.link === "object") return `${lab}<div class="hint nx-linkrow" data-nx-linkrow="sheet">시트 연결(표 · 차트 값) - 링크가 아닙니다</div>`;
    const v = typeof x.link === "string" ? x.link : "", off = opt.disabled ? " disabled" : "";
    const inp = `<input type="text" data-nx-link="1"${opt.attr ? " " + opt.attr : ""}${off} value="${esc(v)}" placeholder="${esc(opt.placeholder || "https://… · mailto:… · #대상")}" title="${esc(opt.title || LINK_TIP)}" spellcheck="false" style="flex:1;min-width:0">`;
    const btn = `<button type="button" class="chip sm" data-nx-linkopen="1" data-nx-keep="1"${v ? "" : " disabled"} title="${esc(v ? "링크 열기 - Ctrl+클릭과 같다" : "링크가 없습니다")}">열기</button>`;
    return `${lab}<div class="nx-linkrow" style="display:flex;flex:1;gap:4px;align-items:center;min-width:0">${inp}${btn}</div>`;
  }
  /** 링크 열기 - 주소는 새 창(noopener) · 문서 안(#…)은 go(대상 - # 뺀 글, 원래 값). 못 쓰는 값이면 false */
  function linkOpen(v, go) {
    const t = linkSafe(v); if (!t) return false;
    if (t[0] === "#") { if (!go) return false; go(t.slice(1), t); return true; }
    if (root.open) root.open(t, "_blank", "noopener");
    return true;
  }
  /** host 안의 링크 칸 연결 - 글 칸은 바뀔 때(change) 거른 뒤 a.set(id, 값 | ""), [열기]는 a.open(값). 먼저 받는다(화면의 패널 처리기보다).
   *  a = { target(el) → id | null · set(id, v)(없으면 저장은 화면 몫 - 슬라이드 data-k · 그래도 못 쓰는 값 · 없는 대상은 여기서 막는다) · get(id) → 개체(못 쓰는 값이면 칸을 되돌린다) · open(v) ·
   *        locked(id) · check(v) → 까닭 | ""(거른 값 - 없는 대상이면 그 까닭 · 화면마다: 슬라이드 없는 장 · 페이지 없는 책갈피 · 제목 · 시트 없는 탭 · 칸 주소 아님) · toast } */
  function bindLink(host, a) {
    const say = (m) => { if (a.toast) a.toast(m, 4000); };
    const back = (i, id) => { const o = a.get && a.get(id); i.value = o && typeof o.link === "string" ? o.link : ""; };
    host.addEventListener("change", (e) => {
      const i = e.target; if (!i || !i.dataset || !i.dataset.nxLink || !host.contains(i)) return;
      const why = linkWhy(i.value, a.check), t = linkSafe(i.value);
      if (!a.set) {  // 저장은 화면 몫(슬라이드 data-k) - 못 쓰는 값 · 없는 대상만 여기서 막고 칸을 되돌린다(화면 처리기로 가지 않게)
        if (why) { e.stopPropagation(); say(why); i.value = i.defaultValue; }
        return;
      }
      e.stopPropagation();
      const id = a.target(i); if (id == null) return;
      if (a.locked && a.locked(id)) { back(i, id); return; }  // 잠긴 개체 - 칸은 꺼 두지만 다른 길로 와도(0.26.58 규칙)
      if (why) { say(why); back(i, id); return; }
      a.set(id, t);
    }, true);
    host.addEventListener("click", (e) => {
      const b = e.target.closest && e.target.closest("button[data-nx-linkopen]"); if (!b || !host.contains(b) || b.disabled) return;
      e.stopPropagation(); e.preventDefault();
      const row = b.closest(".nx-linkrow"), i = row && row.querySelector("input[data-nx-link]"), t = linkSafe(i ? i.value : "");
      if (!t) { say(LINK_BAD); return; }
      if (a.open) a.open(t, b);
    }, true);
  }
  /** 링크 칸에 초점(기능 찾기 '개체 링크…') - 칸이 있으면 true */
  function linkFocus(host) {
    const i = host && host.querySelector && host.querySelector("input[data-nx-link]:not([disabled])"); if (!i) return false;
    i.focus(); if (i.select) i.select();
    return true;
  }
  /** 편집 화면의 Ctrl+누르기 = 링크 열기 - 개체 층(layer)에 먼저(capture) 받아 고르기 · 끌기로 가지 않게 한다. Shift · Alt 와 같이 누르면 전과 같다(여럿 고르기).
   *  a = { find(e) → 링크 글 | ""(누른 개체의 link) · open(v) } */
  function linkClick(layer, a) {
    let at = 0;
    const hit = (e) => (e.button === 0 && (e.ctrlKey || e.metaKey) && !e.shiftKey && !e.altKey ? linkSafe(a.find(e) || "") : "");
    const stop = (e) => { e.preventDefault(); e.stopPropagation(); if (e.stopImmediatePropagation) e.stopImmediatePropagation(); };
    layer.addEventListener("pointerdown", (e) => { const v = hit(e); if (!v) return; stop(e); at = Date.now(); a.open(v); }, true);
    layer.addEventListener("mousedown", (e) => { const v = hit(e); if (!v) return; stop(e); if (Date.now() - at > 600) a.open(v); at = 0; }, true);  // pointerdown 없이 온 누르기(옛 길)도 연다 - 한 번만
    layer.addEventListener("click", (e) => { if (hit(e)) stop(e); }, true);
  }
  /** 개체 오른쪽 메뉴의 링크 항목(0.26.65 - 세 편집기 같은 문구 · 차례) - l = { v(지금 link 글 - 시트 연결 객체 · 못 쓰는 값은 없음으로) · focus()(속성 탭 링크 칸 = 기능 찾기 objLink 와 같은 일) · open(v) · clear() }.
   *  '링크…' → (링크가 있으면) '링크 열기' · '링크 지우기'. 잠긴 개체는 '링크 열기' 만(링크가 없으면 항목 없음 - 잠긴 개체의 값은 바꾸지 않는다) */
  function linkItems(l, locked) {
    if (!l) return [];
    const v = linkSafe(typeof l.v === "string" ? l.v : ""), open = { label: "링크 열기", keep: true, act: () => l.open && l.open(v) };
    if (locked) return v ? [open] : [];
    return [{ label: "링크…", act: () => l.focus && l.focus() }, ...(v ? [open, { label: "링크 지우기", act: () => l.clear && l.clear() }] : [])];
  }
  /** 기능 찾기 등록(id objLink - 세 편집기 같은 id · 이름) - opt: n(링크를 걸 수 있는 고른 개체 수 - 잠긴 것 · 선 · 차트 뺌) · run() · group */
  function linkCommand(opt = {}) {
    const n = opt.n || 0;
    return { id: "objLink", label: "개체 링크…", group: opt.group || "개체", kw: "link hyperlink url 링크 하이퍼링크 주소 개체 그림 도형 글 상자", disabled: !n, why: n ? "" : "링크를 걸 개체(그림 · 도형 · 글 상자 - 잠기지 않은 것)를 고른 뒤 쓸 수 있습니다", run: () => opt.run && opt.run() };
  }

  // ---------------------------------------------------------------- 선 굵기 단위(0.26.58 - 슬라이드는 px 로 저장하고 패널에는 pt 로 보인다 · 페이지 · 시트는 pt 저장)
  /** px → pt(소수 둘째 자리) */
  const lwPt = (px) => Math.round(+px * 0.75 * 100) / 100;
  /** pt → px(소수 둘째 자리) - old(지금 저장 값 px)를 주면 그 값이 같은 pt 로 보이는 한 old 를 그대로(1.5px = 1.13pt → 다시 1.13pt 를 골라도 1.5px · 왕복 오차 없음) */
  function lwPx(pt, old) {
    const p = +pt; if (!isFinite(p)) return old;
    if (typeof old === "number" && isFinite(old) && lwPt(old) === Math.round(p * 100) / 100) return old;
    return Math.round((p / 0.75) * 100) / 100;
  }

  // ---------------------------------------------------------------- 차트 계열 색(0.26.58 - 슬라이드 · 시트 차트 속성의 '계열 색' 칸 · 같은 꼴 · 이름표 · 같은 데이터 규칙 colors[i])
  /** 계열 색 칸(.pp 의 이름표 + 단추 묶음) - items = 계열마다 그 화면의 색 단추 HTML · opt.reset = '기본 색으로' 단추 HTML(있으면 끝에) · 하나도 없으면 "" */
  function seriesRow(items, opt = {}) {
    if (!items || !items.length) return "";
    return `<label>${esc(opt.label || "계열 색")}</label><div class="nx-ser">${items.join("")}${opt.reset || ""}</div>`;
  }
  /** 계열 색을 바꾼 새 colors 배열(순수) - i 번째를 v 로(빈 값 = 기본 색 - 그 자리를 비운다) · 모자란 앞자리는 pad(j)(기본 "" = 기본 색) · 끝의 빈 자리는 줄이고 모두 비면 null(필드 삭제) */
  function seriesColors(colors, i, v, pad) {
    const c = Array.isArray(colors) ? colors.slice() : [], at = Math.max(0, i | 0);
    while (c.length < at) c.push(pad ? pad(c.length) : "");
    c[at] = v || "";
    while (c.length && !c[c.length - 1]) c.pop();
    return c.length ? c : null;
  }

  /** 비율 고정 기억(문서에 저장하지 않는다 - 이 브라우저 · 편집기별 · 개체 종류별). 기본 = 그림 켬 · 도형 · 글 상자 · 차트 끔(Excel 과 같다) */
  const LOCK_LS = "nexa-sizelock:";
  function lockOn(ed, kind) {
    try { const v = root.localStorage && root.localStorage.getItem(LOCK_LS + ed + ":" + kind); if (v === "1") return true; if (v === "0") return false; } catch (e) { /* 저장소를 못 씀 - 기본값 */ }
    return kind === "image";
  }
  function setLock(ed, kind, on) { try { if (root.localStorage) root.localStorage.setItem(LOCK_LS + ed + ":" + kind, on ? "1" : "0"); } catch (e) { /* 저장소를 못 씀 - 이번 패널만 */ } }
  /** 비율 고정 크기(순수) - cur {w, h} 의 비율로 key("w" | "h")를 v 로 → { w, h } | null(잘못된 값). opt.digits(px 0 · mm 1) · opt.min(최소 - 기본 1). 비율을 모르면(한쪽 0) 바꾼 쪽만 */
  function lockedSize(cur, key, v, opt = {}) {
    v = +v; if (!(v > 0) || !isFinite(v)) return null;
    const p = Math.pow(10, Math.max(0, opt.digits | 0)), mn = opt.min === undefined ? 1 : +opt.min, r = (x) => Math.max(mn, Math.round(x * p) / p);
    const w = +(cur && cur.w) || 0, h = +(cur && cur.h) || 0, ok = w > 0 && h > 0;
    return key === "w" ? { w: r(v), h: ok ? r((v * h) / w) : h } : { w: ok ? r((v * w) / h) : w, h: r(v) };
  }
  /** 가로세로 비율 고정 그림(사슬) */
  const LINK_SVG = `<svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true" focusable="false"><path d="M6.6 9.4l2.8-2.8M7.3 4.6l1.2-1.2a2.6 2.6 0 0 1 3.7 3.7L11 8.3M8.7 11.4l-1.2 1.2a2.6 2.6 0 0 1-3.7-3.7L5 7.7" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>`;
  /** 크기 묶음(.pp 의 이름표 + 칸들) - 한 줄 `가로 [ ] 🔗 세로 [ ]` + 그림이면 `배율 가로 [ %] 세로 [ %]` · `원본 크기 W × H px [원래 크기]`.
   *  o = { w, h, crop? } · opt:
   *    unit("px" | "mm" - 이름표 옆) · ed(편집기 이름 - 비율 고정 기억 열쇠) · kind("image" | "shape" | "text" | "chart" - 기억 열쇠 · 기본값) ·
   *    attr(k) → 칸에 더할 화면 속성 글(k = w · h · lock · psx · psy - 기본 data-nxs="k" · 시트는 data-d · 슬라이드 w/h 는 data-k · 페이지 w/h 는 data-pn) ·
   *    lock(지금 고정 - 없으면 lockOn(ed, kind) · null 이면 토글을 내지 않는다(선)) · min · step · digits(반올림 자리 - 칸을 따라 고칠 때) ·
   *    mixed [w, h](여럿 고른 값이 다르면 빈 칸 + placeholder 섞임) · label(이름표 - 기본 "크기") ·
   *    picture(true = 그림 줄 둘) · nat { nw, nh } | null(원본 px - 모르면 null) · natFail(true = 못 읽음) · naturalAttr(원래 크기 단추의 화면 속성 글) */
  function sizeRows(o, opt = {}) {
    const attr = opt.attr || ((k) => `data-nxs="${k}"`), unit = opt.unit || "px", kind = opt.kind || "shape", ed = opt.ed || "";
    const lock = opt.lock === null ? null : opt.lock === undefined ? lockOn(ed, kind) : !!opt.lock;
    const mx = (k) => Array.isArray(opt.mixed) && opt.mixed.includes(k), dg = opt.digits === undefined ? (unit === "mm" ? 1 : 0) : opt.digits;
    const mn = opt.min === undefined ? 1 : opt.min, st = opt.step || (unit === "mm" ? 0.5 : 1), w = +o.w || 0, h = +o.h || 0;
    const inp = (k, v, title) => `<input type="number" class="nx-sz-${k}" ${attr(k)} min="${mn}" step="${st}" value="${mx(k) ? "" : esc(v)}"${mx(k) ? ` placeholder="섞임" data-mixed="${k}"` : ""} title="${esc(title)} (${esc(unit)})">`;
    const tog = lock === null ? "" : `<label class="nx-lock" title="가로세로 비율 고정"><input type="checkbox" ${attr("lock")} data-nx-lock="${esc(ed + ":" + kind)}" aria-label="가로세로 비율 고정"${lock ? " checked" : ""}>${LINK_SVG}</label>`;
    const nat = opt.picture && opt.nat && +opt.nat.nw > 0 && +opt.nat.nh > 0 ? { nw: +opt.nat.nw, nh: +opt.nat.nh } : null;
    const NO = root.NexaObjects, base = nat && NO ? NO.naturalSize(nat.nw, nat.nh, o.crop, unit === "mm" ? { unit: "mm", digits: dg } : undefined) : null;
    const data = `data-w0="${w}" data-h0="${h}" data-dg="${dg}" data-mn="${mn}"${base ? ` data-bw="${base.w}" data-bh="${base.h}"` : ""}`;
    let s = `<label>${esc(opt.label || "크기")}(${esc(unit)})</label><div class="nx-sz" ${data}><span>가로</span>${inp("w", w, "가로")}${tog}<span>세로</span>${inp("h", h, "세로")}</div>`;
    if (!opt.picture) return s;
    const sc = base && NO ? NO.scaleOf(w, h, base) : null, NF = root.NexaFormat;
    const pxBase = nat && NO ? NO.naturalSize(nat.nw, nat.nh, o.crop) : null, cut = pxBase && (pxBase.w !== nat.nw || pxBase.h !== nat.nh);
    const natTxt = nat ? (cut ? `${nat.nw} × ${nat.nh} px · 자른 뒤 ${pxBase.w} × ${pxBase.h} px` : `${nat.nw} × ${nat.nh} px`) : opt.natFail ? "그림 파일을 읽지 못했습니다" : "원본 크기 확인 중";
    let scH = NF && NF.scaleHtml ? NF.scaleHtml({ x: sc ? sc.x : "", y: sc ? sc.y : "", attrX: attr("psx"), attrY: attr("psy"), first: sc ? "" : "-" }) : "";
    if (!sc) scH = scH.replace(/<(input|select|button)\b/g, "<$1 disabled");  // 원본을 모르면 배율 칸은 못 쓴다(알게 되면 화면이 다시 그린다)
    s += `<label title="그림 크기를 원본 대비 %로(화면 확대/축소와는 다르다 - 그것은 오른쪽 아래 배율)">크기 배율(%)</label>${scH}`;
    s += `<label>원본 크기</label><div class="nx-sz-nat"><span class="hint" data-pic-nat="1" title="그림 파일의 픽셀 크기 - 자르기가 있으면 남은 부분이 배율 100%">${esc(natTxt)}</span>`
      + `<button type="button" class="chip sm" ${opt.naturalAttr || 'data-nxs="natural"'} title="그림 파일의 원래 픽셀 크기로(배율 100%)"${nat ? "" : " disabled"}>원래 크기</button></div>`;
    return s;
  }
  /** 크기 묶음 칸을 치는 동안 - 비율 고정이면 다른 쪽 칸 · 배율 칸을 따라 보인다(저장은 화면의 change 처리기) · 비율 고정 토글을 기억한다.
   *  host 마다 한 번(세 편집기 공용 - 시트는 자체 처리기가 같은 일을 하므로 lockOnly 로 토글 기억만) */
  function bindSize(host, opt = {}) {
    if (!host || host.__nxSize) return; host.__nxSize = true;
    host.addEventListener("change", (e) => {
      const t = e.target; if (!t || !t.dataset || t.dataset.nxLock === undefined || !host.contains(t)) return;
      const [ed, kind] = t.dataset.nxLock.split(":"); setLock(ed, kind, !!t.checked);
      if (opt.lockOnly) return;  // 시트 - 자체 처리기(drawChange)가 같은 change 를 본다
      e.stopPropagation();
    }, true);
    if (opt.lockOnly) return;
    host.addEventListener("input", (e) => {
      const t = e.target, box = t && t.closest && t.closest(".nx-sz"); if (!box || !host.contains(box) || !t.classList) return;
      const key = t.classList.contains("nx-sz-w") ? "w" : t.classList.contains("nx-sz-h") ? "h" : ""; if (!key) return;
      const d = box.dataset, lk = box.querySelector(".nx-lock input"), other = box.querySelector(key === "w" ? ".nx-sz-h" : ".nx-sz-w");
      if (lk && lk.checked && other && +t.value > 0) { const n = lockedSize({ w: +d.w0, h: +d.h0 }, key, +t.value, { digits: +d.dg, min: +d.mn }); if (n) other.value = String(key === "w" ? n.h : n.w); }
      if (!(+d.bw > 0) || !root.NexaObjects) return;
      const wv = +box.querySelector(".nx-sz-w").value || +d.w0, hv = +box.querySelector(".nx-sz-h").value || +d.h0, sc = root.NexaObjects.scaleOf(wv, hv, { w: +d.bw, h: +d.bh });
      const pp = box.parentNode, scale = pp && pp.querySelector(".nx-scale"); if (!sc || !scale) return;
      const ins = scale.querySelectorAll(".nx-size-in"); if (ins[0]) ins[0].value = String(sc.x); if (ins[1]) ins[1].value = String(sc.y);
    });
  }
  /** 회전 항목(세 화면 같은 문구 · 차례 - 개체 메뉴 · 슬라이드 서식 줄 ↻ ▾) - 머리 '회전 N°' → 0 · 90 · 180 · 270° → 오른쪽 · 왼쪽으로 15°.
   *  abs(도) = 그 각도로 · rel(±15) = 지금에서 더하기(여럿을 고른 화면은 요소마다 더할 수 있게 따로 받는다). 각도는 시계 방향 · 중심 기준 */
  function rotItems(now, abs, rel, flip) {
    return [{ h: "회전 " + now + "°" }, ...[0, 90, 180, 270].map((r) => ({ label: "회전 " + r + "°", on: now === r, act: () => abs(r) })),
      { label: "오른쪽으로 15°", act: () => rel(15) }, { label: "왼쪽으로 15°", act: () => rel(-15) }, ...(flip ? ["-", ...flipItems(flip)] : [])];
  }
  // ---------------------------------------------------------------- 회전 · 뒤집기 한 줄(0.26.59 - 세 편집기 같은 꼴 · 자리 = 순서 · 맞춤 아래)
  /** 뒤집기 [축, 이름] - H = 좌우(flipH) · V = 상하(flipV) - 슬라이드 · 페이지 · 시트 같은 필드 · 문구 */
  const FLIPS = [["H", "좌우 뒤집기"], ["V", "상하 뒤집기"]];
  /** 뒤집기 그림(16px · 인라인 SVG · currentColor) - 가운데 점선 축 + 양쪽 삼각형(한쪽은 강조색 = 뒤집힌 쪽) */
  function flipIcon(k) {
    const body = k === "V"
      ? '<path d="M2 8.5h13" stroke="currentColor" stroke-width="1.2" stroke-dasharray="2 1.5"/><path d="M8.5 1.5l5 5h-10z" style="fill:var(--card,#fff);stroke:currentColor" stroke-width="1.2" stroke-linejoin="round"/><path d="M8.5 15.5l5-5h-10z" style="fill:var(--p,#A91F24);stroke:currentColor" stroke-width="1.2" stroke-linejoin="round"/>'
      : '<path d="M8.5 2v13" stroke="currentColor" stroke-width="1.2" stroke-dasharray="2 1.5"/><path d="M1.5 8.5l5-5v10z" style="fill:var(--card,#fff);stroke:currentColor" stroke-width="1.2" stroke-linejoin="round"/><path d="M15.5 8.5l-5-5v10z" style="fill:var(--p,#A91F24);stroke:currentColor" stroke-width="1.2" stroke-linejoin="round"/>';
    return `<svg class="nx-fl-i" viewBox="0 0 17 17" width="16" height="16" aria-hidden="true" focusable="false">${body}</svg>`;
  }
  /** 메뉴 뒤집기 항목 - f = { h, v(지금 켜짐) · act(k: "H" | "V") } */
  const flipItems = (f) => FLIPS.map(([k, label]) => ({ svg: flipIcon(k), label, on: !!f[k.toLowerCase()], act: () => f.act(k) }));
  /** 회전 · 뒤집기 한 줄 - 회전(°) 숫자 칸 + 좌우 · 상하 뒤집기 아이콘 단추(켜짐 = .on · aria-pressed). 닫힌 도형 · 글 상자 · 그림(선 · 화살표 · 차트는 부르지 않는다).
   *  opt: rot(숫자 칸에 더할 속성 글 · 기본 data-ns="rot" - 슬라이드 data-k="rot" · 페이지 그림 data-pn="rot") · flip(k → 단추 속성 글 · 기본 data-ns="flipH|V" data-v="toggle" - 슬라이드 data-flip="H|V") ·
   *       mixed(회전이 섞임 - 빈 값 · placeholder 섞임) · title(숫자 칸 풍선말) · label(이름표 - 기본 "회전(°)") · bare(이름표 없이 칸 묶음만) · noFlip(뒤집기 단추 없이) · disabled(대상 없음 - 칸 · 단추를 끈다) */
  /** 기능 찾기 항목 - 좌우 뒤집기 · 상하 뒤집기(세 편집기 같은 id · 이름 · 낱말) · opt: n(뒤집을 수 있는 고른 개체 수 - 잠긴 것 · 선 · 표 · 차트 뺌) · run(k: "H" | "V") · group */
  function flipCommands(opt = {}) {
    const n = opt.n || 0, kw = { H: "flip horizontal mirror 좌우 뒤집기 대칭 반전", V: "flip vertical mirror 상하 뒤집기 대칭 반전" };
    return FLIPS.map(([k, label]) => ({ id: "flip" + k, label, group: opt.group || "개체", kw: kw[k], disabled: !n, why: n ? "" : "뒤집을 수 있는 개체(도형 · 글 상자 · 그림 - 잠기지 않은 것)를 고른 뒤 쓸 수 있습니다", run: () => opt.run && opt.run(k) }));
  }
  function rotRow(o, opt = {}) {
    const ra = opt.rot || 'data-ns="rot"', fa = opt.flip || ((k) => `data-ns="flip${k}" data-v="toggle"`), x = o || {}, off = opt.disabled ? " disabled" : "";  // disabled = 회전 · 뒤집기할 대상이 없다(고른 것이 모두 잠김 · 선 등 - canTurn)
    const inp = `<input type="number" ${ra}${off} step="1" value="${opt.mixed ? "" : esc(+x.rot || 0)}"${opt.mixed ? ' placeholder="섞임" data-mixed="rot"' : ""} title="${esc(opt.title || "시계 방향, 가운데 기준")}" style="width:64px">`;
    const btn = ([k, label]) => { const on = !!x["flip" + k]; return `<button type="button" class="nx-ord-b nx-flip-b${on ? " on" : ""}" ${fa(k)}${off} title="${esc(label)}" aria-label="${esc(label)}" aria-pressed="${on ? "true" : "false"}">${flipIcon(k)}</button>`; };
    const box = `<div class="nx-rotrow" role="group" aria-label="회전 · 뒤집기">${inp}${opt.noFlip ? "" : `<span class="nx-ord">${FLIPS.map(btn).join("")}</span>`}</div>`;
    return opt.bare ? box : `<label>${esc(opt.label || "회전(°)")}</label>${box}`;
  }

  /** host 안의 칸 연결 - 단추(data-ns + data-v)는 누를 때, 숫자 칸 · 글 칸(data-ns)은 값이 바뀔 때(change), [색…](data-ns-more)은 공용 색 고르기 창 */
  function bind(host, a) {
    const held = (id) => !!(a.locked && a.locked(id));  // a.locked(id) → true 면 잠긴 개체 - 칸을 눌러도 고치지 않는다(0.26.58 · 패널은 칸을 꺼 두지만 다른 길로 와도)
    const run =(el, key, value) => { const id = a.target(el); if (id == null || held(id)) return; a.set(id, (o) => (key === "shape" ? swapShape(o, value, a.shapeGroups) : apply(o, key, value))); };  // 도형 바꾸기는 부르는 쪽 무리로
    const css = a.color || ((c) => c);
    /** 색 + 투명도를 한 번에(실행 취소 한 단계) - 채움 · 선 · 테두리: 색 부분은 fill · lc · bc 로(투명도를 남기는 규칙 그대로) 넣은 뒤 투명도 칸(falpha · lalpha · balpha)을 고른 값으로 */
    const runColor = (el, key, v) => {
      const ak = ALPHA_OF[key]; if (!v || !ak) return run(el, key, v || "");
      const id = a.target(el); if (id == null || held(id)) return;
      a.set(id, (o) => apply(apply(o, key, base6(v)), ak, HEX.test(v) ? alphaPct(v) : 0));
    };
    /** 선 모양({w(pt), dash})을 한 번에(실행 취소 한 단계) - 굵기는 화면 단위로(px 화면은 pt ÷ 0.75) */
    const runLine = (el, v, unit) => {
      const id = a.target(el); if (id == null || !v || held(id)) return;
      const w = unit === "px" ? Math.round((+v.w / 0.75) * 100) / 100 : +v.w;
      a.set(id, (o) => { let y = o; if (v.dash) y = apply(y, "dash", v.dash); if (+v.w > 0) y = apply(y, "lw", w); return y; });
    };
    const toPt = (el, n) => ((el.dataset && el.dataset.lwu) === "px" || (el.closest && el.closest("[data-lwu=px]")) ? +(+n * 0.75).toFixed(2) : +n);
    host.addEventListener("click", (e) => {
      const lb = e.target.closest && e.target.closest("[data-ns-last]");
      if (lb && host.contains(lb) && root.NexaColor) {  // 분리형 단추의 왼쪽 - 마지막 색 바로
        const key = lb.dataset.nsLast; e.stopPropagation();
        runColor(lb, key, root.NexaColor.last(KIND_OF[key]));
        return;
      }
      const ls = e.target.closest && e.target.closest("[data-ns-lstyle],[data-ns-lsmenu]");
      if (ls && host.contains(ls) && root.NexaColor) {  // 선 모양 분리형 - 왼쪽 = 마지막 굵기 · 모양 · 오른쪽 = 목록(고른 것이 마지막 설정에 합쳐진다)
        e.stopPropagation();
        const unit = ls.dataset.lwu;
        if (ls.dataset.nsLstyle) return runLine(ls, root.NexaColor.lastPick("lstyle", { w: 1, dash: "solid" }), unit);
        let now = {}; try { now = JSON.parse(ls.dataset.now || "{}"); } catch (er) { /* 지금 값 없음 */ }
        root.NexaColor.openLine(ls, now, (part) => { root.NexaColor.lineMerge(part); runLine(ls, { ...part, w: part.w }, unit); });
        return;
      }
      const m = e.target.closest && e.target.closest("[data-ns-more]");
      if (m && host.contains(m) && root.NexaColor) {
        const key = m.dataset.nsMore; e.stopPropagation();
        // 그림자 색(shc)은 #RRGGBB 만 받는다 - 테마 색 묶음 없이 표준 색 · 직접 고르기만(없음 = 검정 기본) · 투명도 줄은 채움 · 선 · 테두리만(그림자는 자체 투명도 칸 · 그라데이션 색은 없음)
        root.NexaColor.open(m, { value: m.dataset.now || "", groups: key === "shc" || key === "effectColor" || key === "frameColor" ? {} : (a.groups && a.groups(key === "g1" || key === "g2" ? "fill" : key === "bc" ? "lc" : key)) || {}, color: css, noneLabel: key === "lc" || key === "bc" || key === "shc" ? "검정(기본)" : key === "effectColor" || key === "frameColor" ? "기본" : "없음",
          alpha: !!ALPHA_OF[key], onPick: (v) => { if (v && KIND_OF[key]) root.NexaColor.setLast(KIND_OF[key], v, css); runColor(m, key, v || ""); } });
        return;
      }
      const b = e.target.closest && e.target.closest("button[data-ns]"); if (!b || !host.contains(b) || b.disabled) return;
      e.stopPropagation(); run(b, b.dataset.ns, b.dataset.v);
      if (root.NexaColor && root.NexaColor.lineMerge) {  // 선 모양 · 굵기를 고르면 '마지막 선 모양'(lstyle)에 합친다 - 다른 도형 · 화면에서 분리형 단추 왼쪽 한 번으로
        if (b.dataset.ns === "dash" && ["solid", "dash", "dot"].includes(b.dataset.v)) root.NexaColor.lineMerge({ dash: b.dataset.v });  // 마지막 선 모양 목록(NexaColor LINE_DASH)은 세 가지만 - 나머지 무늬는 기억하지 않는다
        if (b.dataset.ns === "lw" && +b.dataset.v > 0) root.NexaColor.lineMerge({ w: toPt(b, b.dataset.v) });
      }
    }, true);  // 먼저 받는다 - 화면의 옆 패널 처리기가 패널을 다시 그리기 전에
    host.addEventListener("change", (e) => {
      const i = e.target; if (!i || !i.dataset || !i.dataset.ns || (i.tagName !== "INPUT" && i.tagName !== "SELECT") || !host.contains(i)) return;
      e.stopPropagation();
      if (i.tagName === "SELECT") return run(i, i.dataset.ns, i.value);  // 고르기 칸(도형 바꾸기 shape)
      if (i.type === "text") return run(i, i.dataset.ns, i.value);  // 글 칸(대체 텍스트) - 비운 것도 넘긴다(키 삭제)
      if (i.value === "" && i.dataset.ns === "frameWidth") return run(i, "frameWidth", "");  // 액자 굵기를 비우면 수준 기본(0.26.63)
      if (i.value === "" || !isFinite(+i.value)) return;
      run(i, i.dataset.ns, i.value);
      if (i.dataset.ns === "lw" && +i.value > 0 && root.NexaColor && root.NexaColor.lineMerge) root.NexaColor.lineMerge({ w: toPt(i, i.value) });
    }, true);
  }

  root.NexaShape = { KINDS, PRESET_CATS, presetCats, kindList, kindGroups, kindName, LINES, CLOSED, SWAP_GROUPS, HEADS, EFFECT_LIST, orderItems, rotItems, FLIPS, flipIcon, flipItems, flipCommands, rotRow, canTurn, swapShape,
    ORDERS, orderIcon, orderRow, orderCan, ALIGNS, alignIcon, alignRow, alignItems, alignMenu, alignCommands, alignTo, setAlignTo, ALIGN_TO_LS, LOCK_TIP, lockIcon, lockBtn, lockItem, lockPanel, lockExtra, lockCommand,
    DASH_PAT, DASH_LIST, ARROW_TYPES, ARROW_SIZES, ARROW_LIST, ARROW_SIZE_LIST, arrowOf, endsOf, swapEnds, setArrow, dashIcon, arrowIcon, dashRow, arrowRow, lineFocus, lineCommands,
    EFFECTS, SHAPE_EFFECTS, EFFECT_ALL, SHAPE_EFFECT_LIST, TONES, TONE_LIST, FX_KEYS, canFx, toneIcon, fxIcon, toneRow, effectRow, fxFocus, fxCommands, fxPortable, setFx,
    LINK_TIP, LINK_BAD, linkSafe, linkWhy, linkKind, canLink, setLink, linkTip, linkRow, linkOpen, bindLink, linkFocus, linkClick, linkItems, linkCommand, lwPt, lwPx, seriesRow, seriesColors, LOCK_LS, lockOn, setLock, lockedSize, sizeRows, bindSize, SHADOW_DEF, isLine, base6, alphaPct, alphaHex, gradOf, canBorder, borderOf, shadowOf, apply, rows, mixedOf, menu, bind };
})(typeof window !== "undefined" ? window : globalThis);
