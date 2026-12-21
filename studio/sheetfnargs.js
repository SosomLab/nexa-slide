/* nexa-slide 시트 - 수식 인수 도움말 자료 + 순수 함수(Excel 의 수식 입력 도움말과 같게).
   - 자료: 함수 237개(sheetcalc.js FUNCS 와 1:1 - tests/sheet_arg_help_check.js)의 인수 [{n 이름, d 설명, opt 선택, rep 반복, end 반복 뒤 마지막, vals [[값, 설명]…]}]
     원문은 줄이려고 [이름, 설명, 값 목록 키] 꼴로 적고 불러올 때 펼친다. 이름이 [ ] 로 싸였으면 선택 인수, 끝이 … 이면 반복 인수(반복 묶음은 뒤에 모여 있고 하나 이상),
     끝이 ! 이면 반복 묶음 뒤의 마지막 인수(LET · LAMBDA · MAP 의 계산 - 닫는 괄호 바로 앞의 인수만 그것으로 본다).
   - argAt(text, caret): 편집 글 + 커서 → 지금 어느 함수의 몇 번째 인수인가(중첩 · 따옴표 · 시트 이름 '…' · 구조적 참조 [ ] · 배열 상수 { } · 닫지 않은 괄호)
   - slotOf(fn, index, count, closed): 인수 순번 → 자료의 인수 자리(반복 인수는 돌아가며) · over(인수가 너무 많음)
   - sigParts(fn, slot): 서명 조각(굵게 보일 자리) · suggest(fn, slot, prefix): 값 제안 거르기
   화면(sheetx.js 자동 완성 상자 #acBox)이 쓰고, node 에서도 불러 시험한다(module.exports). 문구는 시트 화면과 같이 한국어만(시트는 #help · #toast 만 번역). */
(function (root) {
  "use strict";
  // ---------------------------------------------------------------- 값 제안 목록
  const V = {
    bool: [["TRUE", "참"], ["FALSE", "거짓"]],
    rl: [["TRUE", "근사 일치 - 첫 열이 오름차순이어야 함(생략하면 이것)"], ["FALSE", "정확히 일치"]],
    mt: [["1", "작거나 같은 값 중 가장 큰 값 - 오름차순(기본)"], ["0", "정확히 일치"], ["-1", "크거나 같은 값 중 가장 작은 값 - 내림차순"]],
    xm: [["0", "정확히 일치(기본)"], ["-1", "정확히 일치 또는 다음으로 작은 값"], ["1", "정확히 일치 또는 다음으로 큰 값"], ["2", "와일드카드(* ? ~) 일치"]],
    xs: [["1", "처음부터 찾기(기본)"], ["-1", "끝에서부터 찾기"], ["2", "이진 검색 - 오름차순 정렬"], ["-2", "이진 검색 - 내림차순 정렬"]],
    st: [["1", "AVERAGE - 평균"], ["2", "COUNT - 숫자 칸 수"], ["3", "COUNTA - 비어 있지 않은 칸 수"], ["4", "MAX - 최댓값"], ["5", "MIN - 최솟값"], ["6", "PRODUCT - 곱"],
      ["7", "STDEV - 표본 표준 편차"], ["8", "STDEVP - 모표준 편차"], ["9", "SUM - 합계"], ["10", "VAR - 표본 분산"], ["11", "VARP - 모분산"],
      ["101", "AVERAGE(숨긴 행 제외)"], ["102", "COUNT(숨긴 행 제외)"], ["103", "COUNTA(숨긴 행 제외)"], ["104", "MAX(숨긴 행 제외)"], ["105", "MIN(숨긴 행 제외)"], ["106", "PRODUCT(숨긴 행 제외)"],
      ["107", "STDEV(숨긴 행 제외)"], ["108", "STDEVP(숨긴 행 제외)"], ["109", "SUM(숨긴 행 제외)"], ["110", "VAR(숨긴 행 제외)"], ["111", "VARP(숨긴 행 제외)"]],
    wd: [["1", "일요일 1 ~ 토요일 7(기본)"], ["2", "월요일 1 ~ 일요일 7"], ["3", "월요일 0 ~ 일요일 6"], ["11", "월요일 1 ~ 일요일 7"], ["12", "화요일 1 ~ 월요일 7"], ["13", "수요일 1 ~ 화요일 7"],
      ["14", "목요일 1 ~ 수요일 7"], ["15", "금요일 1 ~ 목요일 7"], ["16", "토요일 1 ~ 금요일 7"], ["17", "일요일 1 ~ 토요일 7"]],
    wn: [["1", "주가 일요일에 시작(기본)"], ["2", "주가 월요일에 시작"], ["11", "월요일에 시작"], ["12", "화요일에 시작"], ["13", "수요일에 시작"], ["14", "목요일에 시작"], ["15", "금요일에 시작"],
      ["16", "토요일에 시작"], ["17", "일요일에 시작"], ["21", "ISO 8601 - 월요일 시작 · 목요일이 든 주가 1주"]],
    dd: [['"Y"', "만 년 수"], ['"M"', "만 개월 수"], ['"D"', "날 수"], ['"MD"', "년 · 개월을 뺀 날 수"], ['"YM"', "년을 뺀 개월 수"], ['"YD"', "년을 뺀 날 수"]],
    basis: [["0", "미국(NASD) 30/360(기본)"], ["1", "실제/실제"], ["2", "실제/360"], ["3", "실제/365"], ["4", "유럽 30/360"]],
    we: [["1", "토요일 · 일요일(기본)"], ["2", "일요일 · 월요일"], ["3", "월요일 · 화요일"], ["4", "화요일 · 수요일"], ["5", "수요일 · 목요일"], ["6", "목요일 · 금요일"], ["7", "금요일 · 토요일"],
      ["11", "일요일만"], ["12", "월요일만"], ["13", "화요일만"], ["14", "수요일만"], ["15", "목요일만"], ["16", "금요일만"], ["17", "토요일만"]],
    tf: [['"#,##0"', "천 단위 쉼표"], ['"#,##0.00"', "쉼표 · 소수 둘째 자리"], ['"0.00"', "소수 둘째 자리"], ['"0%"', "백분율"], ['"yyyy-mm-dd"', "날짜"], ['"yyyy-mm-dd hh:mm"', "날짜와 시각"],
      ['"hh:mm"', "시:분"], ['"hh:mm:ss"', "시:분:초"], ['"dddd"', "요일 이름"]],
    ci: [['"address"', "첫 칸 주소($A$1)"], ['"col"', "열 번호"], ['"row"', "행 번호"], ['"contents"', "칸 값"], ['"type"', "형 - b 빈 칸 · l 글 · v 값"]],
    ord: [["0", "내림차순 - 큰 값이 1위(기본)"], ["1", "오름차순 - 작은 값이 1위"]],
    pt: [["0", "기말 - 기간 끝에 납입(기본)"], ["1", "기초 - 기간 처음에 납입"]],
    so: [["1", "오름차순(기본)"], ["-1", "내림차순"]],
    bycol: [["FALSE", "행끼리 비교(기본)"], ["TRUE", "열끼리 비교"]],
    sortcol: [["FALSE", "행을 정렬(기본)"], ["TRUE", "열을 정렬"]],
    once: [["FALSE", "고유한 값 모두(기본)"], ["TRUE", "딱 한 번 나온 값만"]],
    ie: [["TRUE", "빈 칸 무시"], ["FALSE", "빈 칸도 넣기"]],
    abs: [["1", "$A$1 - 절대(기본)"], ["2", "A$1 - 행만 고정"], ["3", "$A1 - 열만 고정"], ["4", "A1 - 상대"]],
    a1: [["TRUE", "A1 꼴(기본)"], ["FALSE", "R1C1 꼴"]],
    ign: [["0", "모두 유지(기본)"], ["1", "빈 칸 무시"], ["2", "오류 무시"], ["3", "빈 칸 · 오류 무시"]],
    scan: [["FALSE", "행 방향으로 읽기(기본)"], ["TRUE", "열 방향으로 읽기"]],
    strict: [["0", "간단(기본)"], ["1", "엄격 - 글을 따옴표로"]],
    mm: [["0", "대소문자 구분(기본)"], ["1", "대소문자 무시"]],
    me: [["0", "글 끝을 구분자로 보지 않음(기본)"], ["1", "글 끝도 구분자로"]],
    ignE: [["FALSE", "빈 값도 넣기(기본)"], ["TRUE", "빈 값 무시"]],
    fh: [["0", "머리글 없음"], ["1", "머리글 있음 · 보이지 않음"], ["2", "머리글 없음 · 만들어 보임"], ["3", "머리글 있음 · 보임"]],
    td: [["0", "합계 없음"], ["1", "총합계(기본)"], ["2", "총합계와 소계"], ["-1", "총합계를 위에"], ["-2", "총합계 · 소계를 위에"]],
    agg: [["SUM", "합계"], ["AVERAGE", "평균"], ["COUNT", "숫자 개수"], ["COUNTA", "비어 있지 않은 개수"], ["MAX", "최댓값"], ["MIN", "최솟값"], ["MEDIAN", "가운데 값"], ["PRODUCT", "곱"]],
    nocomma: [["FALSE", "쉼표 넣기(기본)"], ["TRUE", "쉼표 없음"]],
    d360: [["FALSE", "미국(NASD) 방식(기본)"], ["TRUE", "유럽 방식"]],
    cm: [["0", "음수는 0 쪽으로(기본)"], ["1", "음수는 0 에서 멀어지게"]],
    fm: [["0", "음수는 0 에서 멀어지게(기본)"], ["1", "음수는 0 쪽으로"]],
  };
  // ---------------------------------------------------------------- 함수별 인수(원문)
  const nums = (w, d) => [[w + "1", d], ["[" + w + "2]…", "더 넣을 " + w + " · 범위(255개까지)"]];
  const crit = (lead) => [...lead, ["조건 범위1", "조건을 볼 범위"], ["조건1", "조건(예 \">10\" · \"사과\" · A1)"], ["[조건 범위2]…", "더 볼 범위"], ["[조건2]…", "그 범위의 조건"]];
  const SRC = {
    SUM: nums("수", "더할 수 · 범위"), AVERAGE: nums("수", "평균 낼 수 · 범위"), MEDIAN: nums("수", "가운데 값을 찾을 수 · 범위"), PRODUCT: nums("수", "곱할 수 · 범위"),
    MIN: nums("수", "최솟값을 찾을 수 · 범위"), MAX: nums("수", "최댓값을 찾을 수 · 범위"), COUNT: nums("값", "숫자 칸을 셀 값 · 범위"), COUNTA: nums("값", "비어 있지 않은 칸을 셀 값 · 범위"),
    COUNTBLANK: [["범위", "빈 칸을 셀 범위"]],
    SUMIF: [["범위", "조건을 볼 범위"], ["조건", "더할 칸의 조건(예 \">10\" · \"사과\" · A1)"], ["[합 범위]", "더할 범위 - 생략하면 범위"]],
    SUMIFS: crit([["합 범위", "더할 범위"]]), COUNTIF: [["범위", "셀 범위"], ["조건", "셀 칸의 조건(예 \">10\" · \"사과*\")"]], COUNTIFS: crit([]),
    AVERAGEIF: [["범위", "조건을 볼 범위"], ["조건", "평균 낼 칸의 조건"], ["[평균 범위]", "평균 낼 범위 - 생략하면 범위"]], AVERAGEIFS: crit([["평균 범위", "평균 낼 범위"]]),
    SUMPRODUCT: [["배열1", "곱할 첫 배열"], ["[배열2]…", "같은 크기의 배열"]],
    ROUND: [["수", "반올림할 수"], ["자릿수", "소수 자릿수(음수면 정수 쪽 - -2 = 백 단위)"]], ROUNDUP: [["수", "올림할 수"], ["자릿수", "소수 자릿수(음수면 정수 쪽)"]],
    ROUNDDOWN: [["수", "내림할 수"], ["자릿수", "소수 자릿수(음수면 정수 쪽)"]], INT: [["수", "내림해 정수로 만들 수"]], ABS: [["수", "절댓값을 구할 수"]],
    MOD: [["수", "나뉠 수"], ["나눌 수", "나누는 수(0 이면 #DIV/0!)"]],
    IF: [["조건", "참 · 거짓을 가릴 식(예 A1>10)"], ["참일 때", "조건이 참이면 돌려줄 값"], ["[거짓일 때]", "조건이 거짓이면 돌려줄 값 - 생략하면 FALSE"]],
    IFS: [["조건1", "처음 볼 조건"], ["값1", "조건1 이 참일 때 값"], ["[조건2]…", "다음 조건"], ["[값2]…", "그 조건이 참일 때 값"]],
    IFERROR: [["값", "계산할 식"], ["오류일 때", "값이 오류면 대신 돌려줄 값"]], IFNA: [["값", "계산할 식"], ["#N/A 일 때", "값이 #N/A 면 대신 돌려줄 값"]],
    SWITCH: [["식", "견줄 값"], ["값1", "식과 견줄 값"], ["결과1", "값1 과 같을 때 결과"], ["[기본 또는 값2]…", "다음 견줄 값(마지막 하나만 남으면 기본값)"], ["[결과2]…", "그 값과 같을 때 결과"]],
    CHOOSE: [["번호", "몇 번째 값을 고를지(1부터)"], ["값1", "첫 값"], ["[값2]…", "다음 값"]],
    AND: [["조건1", "참 · 거짓을 가릴 식"], ["[조건2]…", "더 볼 조건 - 모두 참이면 TRUE"]], OR: [["조건1", "참 · 거짓을 가릴 식"], ["[조건2]…", "더 볼 조건 - 하나라도 참이면 TRUE"]],
    NOT: [["조건", "뒤집을 참 · 거짓"]],
    VLOOKUP: [["찾을 값", "표 범위의 첫 열에서 찾을 값"], ["표 범위", "찾을 범위(첫 열에서 찾고 오른쪽 열을 돌려줌)"], ["열 번호", "돌려줄 열 - 표 범위의 첫 열이 1"], ["[일치 방식]", "TRUE 근사 · FALSE 정확히", "rl"]],
    HLOOKUP: [["찾을 값", "표 범위의 첫 행에서 찾을 값"], ["표 범위", "찾을 범위(첫 행에서 찾고 아래 행을 돌려줌)"], ["행 번호", "돌려줄 행 - 표 범위의 첫 행이 1"], ["[일치 방식]", "TRUE 근사 · FALSE 정확히", "rl"]],
    MATCH: [["찾을 값", "찾을 값"], ["찾을 범위", "찾을 한 줄(행 또는 열)"], ["[일치 방식]", "1 · 0 · -1 - 생략하면 1", "mt"]],
    INDEX: [["범위", "값을 꺼낼 범위"], ["행 번호", "범위 안의 행(0 = 열 전체)"], ["[열 번호]", "범위 안의 열(0 = 행 전체)"]],
    LOOKUP: [["찾을 값", "찾을 값(찾을 줄은 오름차순)"], ["찾을 줄", "찾을 한 줄"], ["[결과 줄]", "같은 자리의 값을 돌려줄 줄 - 생략하면 찾을 줄"]],
    XLOOKUP: [["찾을 값", "찾을 값"], ["찾을 범위", "찾을 한 줄"], ["돌려줄 범위", "같은 자리의 값을 돌려줄 범위"], ["[없을 때]", "찾지 못하면 돌려줄 값 - 생략하면 #N/A"],
      ["[일치 방식]", "0 · -1 · 1 · 2 - 생략하면 0(정확히)", "xm"], ["[검색 방식]", "1 · -1 · 2 · -2 - 생략하면 1(처음부터)", "xs"]],
    ADDRESS: [["행 번호", "주소의 행"], ["열 번호", "주소의 열"], ["[참조 유형]", "1 ~ 4 - 생략하면 1($A$1)", "abs"], ["[A1 꼴]", "TRUE A1 · FALSE R1C1", "a1"], ["[탭 이름]", "앞에 붙일 탭 이름"]],
    RAND: [], RANDBETWEEN: [["아래", "가장 작은 정수"], ["위", "가장 큰 정수"]],
    CONCAT: [["글1", "이을 글 · 범위"], ["[글2]…", "더 이을 글"]], CONCATENATE: [["글1", "이을 글"], ["[글2]…", "더 이을 글"]],
    TEXTJOIN: [["구분자", "사이에 넣을 글(예 \", \")"], ["빈 칸 무시", "TRUE 빈 칸 무시 · FALSE 넣기", "ie"], ["글1", "이을 글 · 범위"], ["[글2]…", "더 이을 글"]],
    LEFT: [["글", "자를 글"], ["[글자 수]", "왼쪽에서 가져올 글자 수 - 생략하면 1"]], RIGHT: [["글", "자를 글"], ["[글자 수]", "오른쪽에서 가져올 글자 수 - 생략하면 1"]],
    MID: [["글", "자를 글"], ["시작", "가져올 첫 글자 자리(1부터)"], ["글자 수", "가져올 글자 수"]], LEN: [["글", "글자 수를 셀 글"]], TRIM: [["글", "앞뒤 · 겹친 공백을 정리할 글"]],
    UPPER: [["글", "대문자로 바꿀 글"]], LOWER: [["글", "소문자로 바꿀 글"]],
    SUBSTITUTE: [["글", "바꿀 글이 든 글"], ["옛 글", "찾아 바꿀 글"], ["새 글", "대신 넣을 글"], ["[몇 번째]", "몇 번째 것만 바꿀지 - 생략하면 모두"]],
    FIND: [["찾을 글", "찾을 글(대소문자 구분)"], ["글", "찾을 곳"], ["[시작]", "찾기 시작할 자리 - 생략하면 1"]],
    SEARCH: [["찾을 글", "찾을 글(* ? 가능 · 대소문자 무시)"], ["글", "찾을 곳"], ["[시작]", "찾기 시작할 자리 - 생략하면 1"]],
    VALUE: [["글", "숫자로 바꿀 글"]], TEXT: [["값", "형식을 입힐 값"], ["형식", "표시 형식 코드(따옴표 안)", "tf"]], TODAY: [], NOW: [],
    DATE: [["년", "연도(예 2026)"], ["월", "월(1 ~ 12 - 넘으면 다음 해로)"], ["일", "일(넘으면 다음 달로)"]],
    YEAR: [["날짜", "연도를 꺼낼 날짜"]], MONTH: [["날짜", "월을 꺼낼 날짜"]], DAY: [["날짜", "일을 꺼낼 날짜"]],
    WEEKDAY: [["날짜", "요일 번호를 구할 날짜"], ["[반환 유형]", "번호 매기는 방식 - 생략하면 1", "wd"]],
    EDATE: [["시작 날짜", "기준 날짜"], ["개월 수", "더할 달 수(음수면 앞으로)"]], EOMONTH: [["시작 날짜", "기준 날짜"], ["개월 수", "몇 달 뒤 달의 마지막 날(0 = 그 달)"]],
    ROW: [["[참조]", "행 번호를 구할 칸 - 생략하면 이 칸"]], COLUMN: [["[참조]", "열 번호를 구할 칸 - 생략하면 이 칸"]], ROWS: [["범위", "행 수를 셀 범위"]], COLUMNS: [["범위", "열 수를 셀 범위"]],
    INDIRECT: [["주소 글", "참조로 바꿀 주소 글(예 \"B\"&A1)"], ["[A1 꼴]", "TRUE A1 · FALSE R1C1", "a1"]],
    OFFSET: [["기준", "옮길 기준 칸 · 범위"], ["행", "아래로 옮길 행 수(음수면 위)"], ["열", "오른쪽으로 옮길 열 수(음수면 왼쪽)"], ["[높이]", "결과 범위의 행 수 - 생략하면 기준과 같게"], ["[너비]", "결과 범위의 열 수 - 생략하면 기준과 같게"]],
    SUBTOTAL: [["함수 번호", "부분합 방식(9 = 합계)", "st"], ["범위1", "부분합을 낼 범위"], ["[범위2]…", "더 넣을 범위"]],
    HYPERLINK: [["주소", "열 링크 주소(웹 주소 · #탭!A1)"], ["[보일 글]", "칸에 보일 글 - 생략하면 주소"]],
    ISBLANK: [["값", "빈 칸인지 볼 값"]], ISNUMBER: [["값", "숫자인지 볼 값"]], ISTEXT: [["값", "글인지 볼 값"]], ISERROR: [["값", "오류인지 볼 값"]], ISNA: [["값", "#N/A 인지 볼 값"]],
    FILTER: [["배열", "거를 범위"], ["조건", "행(열)마다 참 · 거짓인 배열(예 B2:B9>10)"], ["[없을 때]", "남는 것이 없으면 돌려줄 값 - 생략하면 #CALC!"]],
    SORT: [["배열", "정렬할 범위"], ["[기준 번호]", "기준 열(행) 번호 - 생략하면 1"], ["[정렬 순서]", "1 오름차순 · -1 내림차순", "so"], ["[열 방향]", "FALSE 행 정렬 · TRUE 열 정렬", "sortcol"]],
    SORTBY: [["배열", "정렬할 범위"], ["기준 배열1", "정렬 기준 범위"], ["[정렬 순서1]", "1 오름차순 · -1 내림차순", "so"], ["[기준 배열2]…", "다음 기준 범위"], ["[정렬 순서2]…", "그 기준의 순서", "so"]],
    UNIQUE: [["배열", "중복을 뺄 범위"], ["[열 방향]", "FALSE 행끼리 · TRUE 열끼리", "bycol"], ["[한 번만]", "TRUE 딱 한 번 나온 것만", "once"]],
    SEQUENCE: [["행 수", "만들 행 수"], ["[열 수]", "만들 열 수 - 생략하면 1"], ["[시작]", "첫 수 - 생략하면 1"], ["[간격]", "늘어날 크기 - 생략하면 1"]],
    TRANSPOSE: [["배열", "행 · 열을 바꿀 범위"]],
    LET: [["이름1", "붙일 이름"], ["값1", "그 이름의 값"], ["[이름2]…", "다음 이름"], ["[값2]…", "그 이름의 값"], ["계산!", "이름을 써서 계산할 식(마지막 인수)"]],
    DATEDIF: [["시작 날짜", "앞 날짜"], ["끝 날짜", "뒤 날짜(시작보다 앞이면 #NUM!)"], ["단위", "셀 단위(따옴표 안)", "dd"]],
    NETWORKDAYS: [["시작 날짜", "첫 날"], ["끝 날짜", "마지막 날"], ["[휴일]", "뺄 휴일 날짜 범위"]], WORKDAY: [["시작 날짜", "기준 날"], ["평일 수", "더할 평일 수(음수면 앞으로)"], ["[휴일]", "뺄 휴일 날짜 범위"]],
    XMATCH: [["찾을 값", "찾을 값"], ["찾을 범위", "찾을 한 줄"], ["[일치 방식]", "0 · -1 · 1 · 2 - 생략하면 0(정확히)", "xm"], ["[검색 방식]", "1 · -1 · 2 · -2 - 생략하면 1(처음부터)", "xs"]],
    TAKE: [["배열", "가져올 범위"], ["행 수", "앞에서 가져올 행 수(음수면 뒤에서)"], ["[열 수]", "앞에서 가져올 열 수(음수면 뒤에서)"]],
    DROP: [["배열", "뺄 범위"], ["행 수", "앞에서 뺄 행 수(음수면 뒤에서)"], ["[열 수]", "앞에서 뺄 열 수(음수면 뒤에서)"]],
    CHOOSECOLS: [["배열", "고를 범위"], ["열 번호1", "고를 열(음수면 뒤에서)"], ["[열 번호2]…", "더 고를 열"]], CHOOSEROWS: [["배열", "고를 범위"], ["행 번호1", "고를 행(음수면 뒤에서)"], ["[행 번호2]…", "더 고를 행"]],
    HSTACK: [["배열1", "옆으로 이을 첫 범위"], ["[배열2]…", "더 이을 범위"]], VSTACK: [["배열1", "아래로 이을 첫 범위"], ["[배열2]…", "더 이을 범위"]],
    TOCOL: [["배열", "한 열로 펼칠 범위"], ["[무시]", "0 ~ 3 - 뺄 것", "ign"], ["[열 방향]", "FALSE 행 방향 · TRUE 열 방향으로 읽기", "scan"]],
    TOROW: [["배열", "한 행으로 펼칠 범위"], ["[무시]", "0 ~ 3 - 뺄 것", "ign"], ["[열 방향]", "FALSE 행 방향 · TRUE 열 방향으로 읽기", "scan"]],
    TEXTSPLIT: [["글", "나눌 글"], ["열 구분자", "열로 나눌 구분자"], ["[행 구분자]", "행으로 나눌 구분자"], ["[빈 값 무시]", "TRUE 빈 값 무시", "ignE"], ["[대소문자]", "0 구분 · 1 무시", "mm"], ["[채울 값]", "모자란 칸에 넣을 값 - 생략하면 #N/A"]],
    TRUNC: [["수", "버릴 수"], ["[자릿수]", "남길 소수 자릿수 - 생략하면 0"]], CEILING: [["수", "올림할 수"], ["배수", "이 배수로 올림"]], FLOOR: [["수", "내림할 수"], ["배수", "이 배수로 내림"]],
    "CEILING.MATH": [["수", "올림할 수"], ["[배수]", "이 배수로 올림 - 생략하면 1"], ["[음수 방식]", "음수를 올리는 쪽", "cm"]],
    "FLOOR.MATH": [["수", "내림할 수"], ["[배수]", "이 배수로 내림 - 생략하면 1"], ["[음수 방식]", "음수를 내리는 쪽", "fm"]],
    MROUND: [["수", "맞출 수"], ["배수", "가장 가까운 이 배수로"]], SQRT: [["수", "제곱근을 구할 수(음수면 #NUM!)"]], POWER: [["수", "밑"], ["지수", "거듭제곱 횟수"]],
    LARGE: [["배열", "찾을 범위"], ["k", "몇 번째로 큰 값(1 = 최댓값)"]], SMALL: [["배열", "찾을 범위"], ["k", "몇 번째로 작은 값(1 = 최솟값)"]],
    "RANK.EQ": [["수", "순위를 구할 수"], ["범위", "견줄 수 범위"], ["[순서]", "0 내림 · 1 오름", "ord"]], RANK: [["수", "순위를 구할 수"], ["범위", "견줄 수 범위"], ["[순서]", "0 내림 · 1 오름", "ord"]],
    MAXIFS: crit([["최대 범위", "최댓값을 찾을 범위"]]), MINIFS: crit([["최소 범위", "최솟값을 찾을 범위"]]),
    "STDEV.S": nums("수", "표본 값 · 범위"), STDEV: nums("수", "표본 값 · 범위"),
    REPT: [["글", "되풀이할 글"], ["번 수", "되풀이 횟수"]], PROPER: [["글", "낱말 첫 글자를 대문자로 바꿀 글"]],
    REPLACE: [["글", "바꿀 글"], ["시작", "바꿀 첫 글자 자리(1부터)"], ["글자 수", "바꿀 글자 수"], ["새 글", "대신 넣을 글"]], EXACT: [["글1", "견줄 글"], ["글2", "견줄 글(대소문자 구분)"]],
    TEXTBEFORE: [["글", "찾을 글"], ["구분자", "이 앞을 가져옴"], ["[몇 번째]", "몇 번째 구분자(음수면 뒤에서) - 생략하면 1"], ["[대소문자]", "0 구분 · 1 무시", "mm"], ["[끝도 구분자]", "0 아님 · 1 글 끝도 구분자", "me"], ["[없을 때]", "구분자가 없으면 돌려줄 값 - 생략하면 #N/A"]],
    TEXTAFTER: [["글", "찾을 글"], ["구분자", "이 뒤를 가져옴"], ["[몇 번째]", "몇 번째 구분자(음수면 뒤에서) - 생략하면 1"], ["[대소문자]", "0 구분 · 1 무시", "mm"], ["[끝도 구분자]", "0 아님 · 1 글 끝도 구분자", "me"], ["[없을 때]", "구분자가 없으면 돌려줄 값 - 생략하면 #N/A"]],
    TIME: [["시", "시(0 ~ 23)"], ["분", "분(0 ~ 59)"], ["초", "초(0 ~ 59)"]], HOUR: [["시각", "시를 꺼낼 시각"]], MINUTE: [["시각", "분을 꺼낼 시각"]], SECOND: [["시각", "초를 꺼낼 시각"]],
    DAYS: [["끝 날짜", "뒤 날짜"], ["시작 날짜", "앞 날짜"]], WEEKNUM: [["날짜", "주 번호를 구할 날짜"], ["[반환 유형]", "주가 시작하는 요일 - 생략하면 1", "wn"]],
    ISERR: [["값", "#N/A 아닌 오류인지 볼 값"]], ISLOGICAL: [["값", "논리값인지 볼 값"]], NA: [], N: [["값", "숫자로 바꿀 값(글은 0 · TRUE 1)"]],
    DATEVALUE: [["날짜 글", "날짜로 읽을 글(예 \"2026-12-20\")"]], TIMEVALUE: [["시각 글", "시각으로 읽을 글(예 \"6:45 PM\")"]],
    XOR: [["조건1", "참 · 거짓을 가릴 식"], ["[조건2]…", "더 볼 조건 - 참이 홀수 개면 TRUE"]],
    SIGN: [["수", "부호를 볼 수"]], EXP: [["수", "e 의 지수"]], LN: [["수", "자연로그를 구할 양수"]], LOG: [["수", "로그를 구할 양수"], ["[밑]", "로그의 밑 - 생략하면 10"]], LOG10: [["수", "상용로그를 구할 양수"]], PI: [],
    QUOTIENT: [["나뉠 수", "나뉠 수"], ["나눌 수", "나누는 수"]], GCD: nums("수", "최대공약수를 구할 수"), LCM: nums("수", "최소공배수를 구할 수"), FACT: [["수", "계승을 구할 0 이상의 수"]],
    COMBIN: [["n", "전체 개수"], ["k", "고를 개수"]], PERMUT: [["n", "전체 개수"], ["k", "고를 개수"]], SUMSQ: nums("수", "제곱해 더할 수"),
    RADIANS: [["도", "라디안으로 바꿀 각(도)"]], DEGREES: [["라디안", "도로 바꿀 각(라디안)"]], SIN: [["라디안", "각(라디안)"]], COS: [["라디안", "각(라디안)"]], TAN: [["라디안", "각(라디안)"]],
    ASIN: [["수", "-1 ~ 1 사이의 값"]], ACOS: [["수", "-1 ~ 1 사이의 값"]], ATAN: [["수", "탄젠트 값"]], ATAN2: [["x", "x 좌표"], ["y", "y 좌표"]],
    ODD: [["수", "가장 가까운 홀수로 올릴 수"]], EVEN: [["수", "가장 가까운 짝수로 올릴 수"]], ISODD: [["수", "홀수인지 볼 수"]], ISEVEN: [["수", "짝수인지 볼 수"]],
    PERCENTILE: [["배열", "값 범위"], ["k", "백분위(0 ~ 1)"]], "PERCENTILE.INC": [["배열", "값 범위"], ["k", "백분위(0 ~ 1)"]], "PERCENTILE.EXC": [["배열", "값 범위"], ["k", "백분위(0 과 1 사이 - 양끝 제외)"]],
    QUARTILE: [["배열", "값 범위"], ["사분위", "0 최소 · 1 · 2 중간 · 3 · 4 최대"]], "QUARTILE.INC": [["배열", "값 범위"], ["사분위", "0 최소 · 1 · 2 중간 · 3 · 4 최대"]],
    "QUARTILE.EXC": [["배열", "값 범위"], ["사분위", "1 · 2 · 3(양끝 제외)"]],
    "VAR.S": nums("수", "표본 값 · 범위"), VAR: nums("수", "표본 값 · 범위"), "VAR.P": nums("수", "모집단 값 · 범위"), VARP: nums("수", "모집단 값 · 범위"),
    "STDEV.P": nums("수", "모집단 값 · 범위"), STDEVP: nums("수", "모집단 값 · 범위"), MODE: nums("수", "최빈값을 찾을 수 · 범위"), "MODE.SNGL": nums("수", "최빈값을 찾을 수 · 범위"),
    AVERAGEA: nums("값", "평균 낼 값(글 0 · TRUE 1)"), MAXA: nums("값", "최댓값을 찾을 값(글 0 · TRUE 1)"), MINA: nums("값", "최솟값을 찾을 값(글 0 · TRUE 1)"),
    GEOMEAN: nums("수", "양수 · 범위"), HARMEAN: nums("수", "양수 · 범위"),
    CORREL: [["배열1", "첫 값 범위"], ["배열2", "같은 크기의 둘째 값 범위"]], RSQ: [["y 범위", "알려진 y 값"], ["x 범위", "알려진 x 값"]], SLOPE: [["y 범위", "알려진 y 값"], ["x 범위", "알려진 x 값"]],
    INTERCEPT: [["y 범위", "알려진 y 값"], ["x 범위", "알려진 x 값"]], FORECAST: [["x", "예측할 x"], ["y 범위", "알려진 y 값"], ["x 범위", "알려진 x 값"]],
    "FORECAST.LINEAR": [["x", "예측할 x"], ["y 범위", "알려진 y 값"], ["x 범위", "알려진 x 값"]], "RANK.AVG": [["수", "순위를 구할 수"], ["범위", "견줄 수 범위"], ["[순서]", "0 내림 · 1 오름", "ord"]],
    PERCENTRANK: [["배열", "값 범위"], ["값", "순위를 구할 값"], ["[자릿수]", "결과 소수 자릿수 - 생략하면 3"]], "PERCENTRANK.INC": [["배열", "값 범위"], ["값", "순위를 구할 값"], ["[자릿수]", "결과 소수 자릿수 - 생략하면 3"]],
    AVEDEV: nums("수", "값 · 범위"), DEVSQ: nums("수", "값 · 범위"),
    PMT: [["이율", "기간당 이율(연 5% 월 납입이면 5%/12)"], ["기간 수", "전체 납입 횟수"], ["현재 가치", "지금 금액(대출액)"], ["[미래 가치]", "마지막 납입 뒤 남길 금액 - 생략하면 0"], ["[납입 시점]", "0 기말 · 1 기초", "pt"]],
    PV: [["이율", "기간당 이율"], ["기간 수", "전체 납입 횟수"], ["납입액", "회마다 내는 금액"], ["[미래 가치]", "마지막 납입 뒤 금액 - 생략하면 0"], ["[납입 시점]", "0 기말 · 1 기초", "pt"]],
    FV: [["이율", "기간당 이율"], ["기간 수", "전체 납입 횟수"], ["납입액", "회마다 내는 금액"], ["[현재 가치]", "지금 금액 - 생략하면 0"], ["[납입 시점]", "0 기말 · 1 기초", "pt"]],
    NPER: [["이율", "기간당 이율"], ["납입액", "회마다 내는 금액"], ["현재 가치", "지금 금액"], ["[미래 가치]", "마지막 납입 뒤 금액 - 생략하면 0"], ["[납입 시점]", "0 기말 · 1 기초", "pt"]],
    RATE: [["기간 수", "전체 납입 횟수"], ["납입액", "회마다 내는 금액"], ["현재 가치", "지금 금액"], ["[미래 가치]", "마지막 납입 뒤 금액 - 생략하면 0"], ["[납입 시점]", "0 기말 · 1 기초", "pt"], ["[추정값]", "처음 어림 이율 - 생략하면 0.1"]],
    IPMT: [["이율", "기간당 이율"], ["회차", "이자를 구할 회차(1 ~ 기간 수)"], ["기간 수", "전체 납입 횟수"], ["현재 가치", "지금 금액"], ["[미래 가치]", "마지막 납입 뒤 금액 - 생략하면 0"], ["[납입 시점]", "0 기말 · 1 기초", "pt"]],
    PPMT: [["이율", "기간당 이율"], ["회차", "원금을 구할 회차(1 ~ 기간 수)"], ["기간 수", "전체 납입 횟수"], ["현재 가치", "지금 금액"], ["[미래 가치]", "마지막 납입 뒤 금액 - 생략하면 0"], ["[납입 시점]", "0 기말 · 1 기초", "pt"]],
    NPV: [["할인율", "기간당 할인율"], ["값1", "기간마다의 현금 흐름 · 범위"], ["[값2]…", "다음 현금 흐름"]], IRR: [["값", "현금 흐름 범위(음수 하나 이상)"], ["[추정값]", "처음 어림 수익률 - 생략하면 0.1"]],
    SLN: [["취득가", "자산 처음 값"], ["잔존가", "내용 연수 끝의 값"], ["내용 연수", "감가상각 기간 수"]],
    DB: [["취득가", "자산 처음 값"], ["잔존가", "내용 연수 끝의 값"], ["내용 연수", "감가상각 기간 수"], ["기간", "구할 기간"], ["[첫해 개월]", "첫해 개월 수 - 생략하면 12"]],
    DDB: [["취득가", "자산 처음 값"], ["잔존가", "내용 연수 끝의 값"], ["내용 연수", "감가상각 기간 수"], ["기간", "구할 기간"], ["[배율]", "체감 배율 - 생략하면 2"]],
    CUMIPMT: [["이율", "기간당 이율"], ["기간 수", "전체 납입 횟수"], ["현재 가치", "지금 금액"], ["시작 회차", "더하기 시작할 회차"], ["끝 회차", "더하기를 마칠 회차"], ["납입 시점", "0 기말 · 1 기초", "pt"]],
    CUMPRINC: [["이율", "기간당 이율"], ["기간 수", "전체 납입 횟수"], ["현재 가치", "지금 금액"], ["시작 회차", "더하기 시작할 회차"], ["끝 회차", "더하기를 마칠 회차"], ["납입 시점", "0 기말 · 1 기초", "pt"]],
    EFFECT: [["명목 이율", "연 명목 이율"], ["연 복리 횟수", "1년에 복리를 붙이는 횟수"]], NOMINAL: [["실효 이율", "연 실효 이율"], ["연 복리 횟수", "1년에 복리를 붙이는 횟수"]],
    "NETWORKDAYS.INTL": [["시작 날짜", "첫 날"], ["끝 날짜", "마지막 날"], ["[주말]", "주말 요일 번호 또는 \"0000011\"(월 ~ 일, 1 = 주말)", "we"], ["[휴일]", "뺄 휴일 날짜 범위"]],
    "WORKDAY.INTL": [["시작 날짜", "기준 날"], ["평일 수", "더할 평일 수(음수면 앞으로)"], ["[주말]", "주말 요일 번호 또는 \"0000011\"", "we"], ["[휴일]", "뺄 휴일 날짜 범위"]],
    YEARFRAC: [["시작 날짜", "앞 날짜"], ["끝 날짜", "뒤 날짜"], ["[기준]", "날 수 세는 방식 - 생략하면 0", "basis"]], ISOWEEKNUM: [["날짜", "ISO 주 번호를 구할 날짜"]],
    DAYS360: [["시작 날짜", "앞 날짜"], ["끝 날짜", "뒤 날짜"], ["[유럽식]", "FALSE 미국 · TRUE 유럽", "d360"]],
    CHAR: [["코드", "글자 코드(1 ~ 255)"]], CODE: [["글", "첫 글자의 코드를 구할 글"]], UNICHAR: [["번호", "유니코드 번호"]], UNICODE: [["글", "첫 글자의 유니코드를 구할 글"]], CLEAN: [["글", "제어 문자를 뺄 글"]],
    FIXED: [["수", "글로 바꿀 수"], ["[자릿수]", "소수 자릿수 - 생략하면 2"], ["[쉼표 없음]", "TRUE 면 쉼표를 넣지 않음", "nocomma"]], DOLLAR: [["수", "통화 글로 바꿀 수"], ["[자릿수]", "소수 자릿수 - 생략하면 0"]],
    NUMBERVALUE: [["글", "숫자로 바꿀 글"], ["[소수점]", "소수점 글자 - 생략하면 ."], ["[자릿점]", "자릿점 글자 - 생략하면 ,"]], T: [["값", "글이면 그대로 · 아니면 빈 글"]],
    ARRAYTOTEXT: [["배열", "글로 바꿀 범위"], ["[형식]", "0 간단 · 1 엄격", "strict"]], VALUETOTEXT: [["값", "글로 바꿀 값"], ["[형식]", "0 간단 · 1 엄격", "strict"]],
    ISFORMULA: [["참조", "수식 칸인지 볼 칸"]], ISREF: [["값", "참조인지 볼 값"]], "ERROR.TYPE": [["오류", "번호를 구할 오류 값"]], TYPE: [["값", "형을 볼 값(1 수 · 2 글 · 4 논리 · 16 오류 · 64 배열)"]],
    ISNONTEXT: [["값", "글이 아닌지 볼 값"]], SHEET: [["[값]", "탭 번호를 구할 참조 · 탭 이름 - 생략하면 이 탭"]], SHEETS: [["[참조]", "탭 수를 셀 참조 - 생략하면 모든 탭"]],
    CELL: [["정보 유형", "구할 정보(따옴표 안)", "ci"], ["[참조]", "볼 칸 - 생략하면 이 칸"]],
    LAMBDA: [["[매개변수]…", "함수 안에서 쓸 이름"], ["계산!", "매개변수로 계산할 식(마지막 인수)"]],
    MAP: [["배열1", "칸마다 넘길 범위"], ["[배열2]…", "같은 크기의 범위"], ["LAMBDA!", "LAMBDA(값1, …) - 칸마다 계산(마지막 인수)"]],
    BYROW: [["배열", "행마다 넘길 범위"], ["LAMBDA", "LAMBDA(행) - 행마다 한 값"]], BYCOL: [["배열", "열마다 넘길 범위"], ["LAMBDA", "LAMBDA(열) - 열마다 한 값"]],
    REDUCE: [["[처음 값]", "누적의 처음 값 - 생략하면 0"], ["배열", "누적할 범위"], ["LAMBDA", "LAMBDA(누적, 값) - 다음 누적 값"]],
    SCAN: [["[처음 값]", "누적의 처음 값 - 생략하면 0"], ["배열", "누적할 범위"], ["LAMBDA", "LAMBDA(누적, 값) - 칸마다 누적 값"]],
    MAKEARRAY: [["행 수", "만들 행 수"], ["열 수", "만들 열 수"], ["LAMBDA", "LAMBDA(행, 열) - 칸마다 값"]],
    GROUPBY: [["행 필드", "묶을 기준 범위"], ["값", "요약할 값 범위"], ["함수", "집계 함수 이름 또는 LAMBDA", "agg"], ["[머리글]", "0 ~ 3 - 생략하면 자동", "fh"], ["[합계 깊이]", "합계 · 소계를 넣을 깊이", "td"],
      ["[정렬 순서]", "정렬 기준 열 번호(음수면 내림차순 · {±n,±m})"], ["[거르기]", "행마다 참 · 거짓인 배열"]],
    PIVOTBY: [["행 필드", "행으로 묶을 범위"], ["열 필드", "열로 묶을 범위"], ["값", "요약할 값 범위"], ["함수", "집계 함수 이름 또는 LAMBDA", "agg"], ["[머리글]", "0 ~ 3 - 생략하면 자동", "fh"],
      ["[행 합계 깊이]", "행 합계 · 소계 깊이", "td"], ["[행 정렬 순서]", "행 정렬 기준(음수면 내림차순)"], ["[열 합계 깊이]", "열 합계 · 소계 깊이", "td"], ["[열 정렬 순서]", "열 정렬 기준(음수면 내림차순)"], ["[거르기]", "행마다 참 · 거짓인 배열"]],
  };
  // ---------------------------------------------------------------- 펼치기
  function expand(row) {
    let [raw, d, vk] = row, n = String(raw), rep = false, end = false, opt = false;
    if (n.endsWith("…")) { rep = true; n = n.slice(0, -1); }
    if (n.endsWith("!")) { end = true; n = n.slice(0, -1); }
    if (/^\[.*\]$/.test(n)) { opt = true; n = n.slice(1, -1); }
    const vals = typeof vk === "string" ? V[vk] : Array.isArray(vk) ? vk : null;
    if (typeof vk === "string" && !vals) throw new Error("값 목록 없음: " + vk);
    const a = { n, d: d || "", opt, rep };
    if (end) a.end = true;
    if (vals) a.vals = vals;
    return a;
  }
  const ARGS = {};
  for (const name of Object.keys(SRC)) ARGS[name] = { name, args: SRC[name].map(expand) };

  // ---------------------------------------------------------------- 편집 글 → 지금 인수
  const IDC = /[A-Za-z0-9_.ㄱ-ㆎ가-힣]/;
  const FN_NAME = /^[A-Za-z_ㄱ-ㆎ가-힣][A-Za-z0-9_.ㄱ-ㆎ가-힣]*$/;
  /** 수식 글을 커서까지 읽어 커서 자리의 상태를 돌려준다(입력마다 한 번 - 글 길이에 비례).
   *  → {frames(바깥 → 안 [{type "(" | "{", fn, index, argStart, open}]), ctx: null | {kind "str" | "sheet" | "br", from, table?}, s(끝까지 읽기 위한 내부 상태)} */
  function scan(text, caret) {
    const st = { stack: [], str: false, sh: false, br: 0, brFrom: -1, brTable: null, brStart: -1, idStart: -1, strFrom: -1, shFrom: -1 };
    for (let i = 0; i < caret && i < text.length; i++) step(text, i, st);
    return st;
  }
  /** 한 글자 읽기 - 따옴표 "…"(""= 따옴표) · 시트 이름 '…'('' = 따옴표) · 구조적 참조 [ ](' 다음 글자는 글자 그대로) · { } · ( ) · , */
  function step(text, i, st) {
    const ch = text[i];
    if (st.skip === i) { st.skip = -1; return; }
    if (st.str) { if (ch === '"') { if (text[i + 1] === '"') st.skip = i + 1; else st.str = false; } return; }
    if (st.sh) { if (ch === "'") { if (text[i + 1] === "'") st.skip = i + 1; else st.sh = false; } return; }
    if (st.br) {
      if (st.esc === i) return;
      if (ch === "'") st.esc = i + 1;
      else if (ch === "[") { st.br++; st.brFrom = i + 1; }
      else if (ch === "]") { st.br--; st.brFrom = -1; }
      return;
    }
    if (ch === '"') { st.str = true; st.strFrom = i; st.idStart = -1; return; }
    if (ch === "'") { st.sh = true; st.shFrom = i; st.idStart = -1; return; }
    if (ch === "[") {
      const id = st.idStart >= 0 ? text.slice(st.idStart, i) : "";
      st.br = 1; st.brFrom = i + 1; st.brStart = i; st.brTable = FN_NAME.test(id) ? id : null; st.idStart = -1; return;
    }
    if (IDC.test(ch)) { if (st.idStart < 0) st.idStart = i; return; }
    const id = st.idStart >= 0 ? text.slice(st.idStart, i) : ""; st.idStart = -1;
    const top = st.stack[st.stack.length - 1];
    if (ch === "(") {
      let fn = FN_NAME.test(id) ? id.toUpperCase().replace(/^(?:_XL(?:FN|WS)\.)+/, "") : null;
      if (fn && /^\d/.test(id)) fn = null;
      st.stack.push({ type: "(", fn, index: 0, argStart: i + 1, open: i, nameStart: fn ? i - id.length : i });
    } else if (ch === ")") {
      while (st.stack.length && st.stack[st.stack.length - 1].type !== "(") st.stack.pop();  // 닫지 않은 { 는 함께 닫는다
      const f = st.stack.pop(); if (f) st.closed = f;
    } else if (ch === "{") st.stack.push({ type: "{" });
    else if (ch === "}") { if (top && top.type === "{") st.stack.pop(); }
    else if (ch === ",") { if (top && top.type === "(") { top.index++; top.argStart = i + 1; } }
  }
  /** 편집 글 + 커서 → {fn, index, start, end, depth, count, closed, prefix, at, ctx} · 함수 괄호 안이 아니면 null.
   *  fn = 가장 안쪽의 이름 있는 함수(맨 괄호 · 배열 상수 안이면 그 바깥 함수) · index = 0부터 인수 순번 · start/end = 지금 인수 글 자리(쉼표 · 괄호 사이)
   *  depth = 열린 함수 수(1 = 바깥) · count/closed = 그 호출의 인수 수 · 닫는 괄호가 있는지 · prefix = 지금 인수의 커서 앞 글(앞 공백 뺀) · at = prefix 시작 자리
   *  ctx = 커서가 글 상수 "…" · 시트 이름 '…' · 구조적 참조 [ ] 안이면 {kind, from} */
  function argAt(text, caret) { return at(text, caret).arg; }
  /** 한 번 읽어 {ok(수식인가), arg(argAt 결과 | null), ctx} - 화면은 이것 하나만 부른다(입력마다 글 한 번) */
  function at(text, caret) {
    text = String(text == null ? "" : text);
    if (text[0] !== "=") return { ok: false, arg: null, ctx: null };
    if (caret == null || caret > text.length) caret = text.length;
    if (caret < 1) return { ok: false, arg: null, ctx: null };
    const st = scan(text, caret);
    const fr = st.stack;
    const ctx = st.str ? { kind: "str", from: st.strFrom } : st.sh ? { kind: "sheet", from: st.shFrom } : st.br ? { kind: "br", from: st.brFrom, start: st.brStart, table: st.brTable } : null;
    let k = fr.length - 1; while (k >= 0 && !(fr[k].type === "(" && fr[k].fn)) k--;
    if (k < 0) return { ok: true, arg: null, ctx };
    const f = fr[k], index = f.index, start = f.argStart, depth = fr.slice(0, k + 1).filter((x) => x.type === "(" && x.fn).length;
    // 커서 뒤를 마저 읽어 지금 인수의 끝 · 인수 수 · 닫는 괄호를 찾는다
    let end = -1, closed = false; st.closed = null;
    for (let i = caret; i < text.length; i++) {
      const before = f.index;
      step(text, i, st);
      if (end < 0 && f.index !== before) end = i;
      if (st.closed === f) { if (end < 0) end = i; closed = true; break; }
    }
    if (end < 0) end = text.length;
    const raw = text.slice(start, caret), lead = raw.length - raw.replace(/^\s+/, "").length;
    return { ok: true, ctx, arg: { fn: f.fn, index, start, end, depth, count: f.index + 1, closed, prefix: raw.slice(lead), at: start + lead, ctx, nameStart: f.nameStart, open: f.open } };
  }
  // ---------------------------------------------------------------- 인수 자리 · 서명 · 값 제안
  function info(fn) { return ARGS[String(fn || "").toUpperCase()] || null; }
  /** 인수 순번 → {slot(자료의 인수 자리 - 없으면 -1), over(인수가 너무 많음)}. 반복 묶음은 돌아가며 · 반복 뒤 마지막 인수(end)는 닫힌 호출의 마지막 인수일 때 */
  function slotOf(fn, index, count, closed) {
    const I = info(fn); if (!I) return { slot: -1, over: false };
    const A = I.args, n = A.length, r0 = A.findIndex((a) => a.rep), endAt = A.findIndex((a) => a.end);
    if (!n) return { slot: -1, over: index > 0 };
    if (r0 < 0) return index < n ? { slot: index, over: false } : { slot: -1, over: true };
    if (index < r0) return { slot: index, over: false };
    const rl = A.slice(r0).filter((a) => a.rep).length;
    if (endAt >= 0 && closed && count != null && index === count - 1 && index >= r0) return { slot: endAt, over: false };
    return { slot: r0 + ((index - r0) % rl), over: false };
  }
  /** 서명 조각 [{t 글, on 지금 인수}] - 함수 이름 · ( · 인수(선택은 [ ]) · 반복 뒤 … · ) */
  function sigParts(fn, slot) {
    const I = info(fn); if (!I) return null;
    const out = [], A = I.args; let lastRep = -1;
    A.forEach((a, i) => { if (a.rep) lastRep = i; });
    A.forEach((a, i) => {
      if (i) out.push({ t: ", " });
      out.push({ t: a.opt ? "[" + a.n + "]" : a.n, on: i === slot, i });
      if (i === lastRep) out.push({ t: ", …" });
    });
    return out;
  }
  function sigText(fn, slot) { const p = sigParts(fn, slot); return p ? info(fn).name + "(" + p.map((x) => x.t).join("") + ")" : ""; }
  /** 값 제안 - 그 인수의 값 목록을 이미 친 글(prefix)로 거른다(대소문자 · 앞 따옴표 무시). 목록이 없으면 [] */
  function suggest(fn, slot, prefix) {
    const I = info(fn), a = I && I.args[slot]; if (!a || !a.vals) return [];
    const typed = String(prefix || "").trim().toUpperCase(), p = typed.replace(/^"/, "");
    return a.vals.filter(([v]) => String(v).replace(/^"/, "").toUpperCase().startsWith(p) && String(v).toUpperCase() !== typed).map(([v, d]) => ({ v, d }));  // 이미 그 값을 다 쳤으면 뺀다(남는 것이 없으면 목록 없음 → Enter = 칸 확정)
  }
  // ---------------------------------------------------------------- 자동 완성 후보(함수 · 이름 · 표 · 열 · 탭 · 값)
  /** 탭 이름을 수식에 쓸 꼴 - 글자 · 숫자 · _ · . 만이고 칸 주소처럼 보이지 않으면 그대로, 아니면 '…'(' 는 '') - sheetcalc tabRef 와 같은 규칙 */
  function tabRef(t) {
    t = String(t);
    const plain = /^[A-Za-z_ㄱ-ㆎ가-힣][A-Za-z0-9_.ㄱ-ㆎ가-힣]*$/.test(t) && !/^[A-Za-z]{1,3}\d+$/.test(t) && !/^[Rr]\d*[Cc]\d*$/.test(t);
    return plain ? t : "'" + t.replace(/'/g, "''") + "'";
  }
  /** 구조적 참조의 열 이름 - [ ] # ' 앞에는 ' (엑셀 규칙) */
  const colRef = (c) => String(c).replace(/([[\]#'])/g, "'$1");
  const ID_END = /([A-Za-z_ㄱ-ㆎ가-힣][A-Za-z0-9_.ㄱ-ㆎ가-힣]*)$/;
  const SPECIAL = [["#All", "표 전체"], ["#Data", "자료 부분"], ["#Headers", "머리글 행"], ["#Totals", "요약 행"], ["#This Row", "이 행"]];
  const up = (s) => String(s).toUpperCase();
  /** 편집 글 + 커서 + 문서 정보 → 상자에 보일 것 {arg, slot, over, mode "" | "val" | "fn" | "col" | "tab", from(넣을 때 바꿀 시작 자리), items [{t, v, d}]}.
   *  env = {fns [함수 이름], names [[이름, 정의]], tables [{name, ref, cols}], curTable(지금 칸이 든 표 | null), tabs [탭 이름], curTab}
   *  차례: 지금 인수의 값 제안 → (아니면) [ 안 열 이름 · ' 뒤 탭 이름 · 이름 자동 완성(함수 먼저 8개 - 전과 같다 · 그 뒤 이름 · 표 · 탭 6개) */
  function complete(text, caret, env) {
    env = env || {}; text = String(text == null ? "" : text);
    if (caret == null || caret > text.length) caret = text.length;
    const r = at(text, caret), a = r.arg, ctx = r.ctx, out = { arg: a, slot: -1, over: false, mode: "", from: caret, items: [] };
    if (!r.ok) return out;
    if (a) {
      const so = slotOf(a.fn, a.index, a.count, a.closed); out.slot = so.slot; out.over = so.over;
      if (so.slot >= 0 && text.slice(caret, a.end).trim() === "" && (!ctx || (ctx.kind === "str" && ctx.from === a.at))) {
        const vs = suggest(a.fn, so.slot, a.prefix);
        if (vs.length) { out.mode = "val"; out.from = a.at; out.items = vs.map((o) => ({ t: "val", v: o.v, d: o.d })); return out; }
      }
    }
    if (ctx && ctx.kind === "br") {
      let from = ctx.from; if (from < 0) return out;
      let p = text.slice(from, caret); if (p[0] === "@") { from++; p = p.slice(1); }
      const tb = ctx.table ? (env.tables || []).find((t) => up(t.name) === up(ctx.table)) : env.curTable;
      if (!tb) return out;
      const P = up(p), items = [];
      for (const [s, d] of SPECIAL) if (up(s).startsWith(P) && (P[0] === "#")) items.push({ t: "col", v: s + "]", d });
      for (const c of tb.cols || []) if (up(c).startsWith(P)) items.push({ t: "col", v: colRef(c) + "]", d: tb.name + " 열" });
      if (items.length) { out.mode = "col"; out.from = from; out.items = items.slice(0, 12); }
      return out;
    }
    if (ctx && ctx.kind === "sheet") {
      const P = up(text.slice(ctx.from + 1, caret)), items = [];
      for (const t of env.tabs || []) if (t !== env.curTab && up(t).startsWith(P)) items.push({ t: "tab", v: "'" + String(t).replace(/'/g, "''") + "'!", d: "탭" });
      if (items.length) { out.mode = "tab"; out.from = ctx.from; out.items = items.slice(0, 12); }
      return out;
    }
    if (ctx) return out;
    const before = text.slice(0, caret), m = ID_END.exec(before);
    if (!m || /[A-Za-z0-9$:]/.test(before.slice(0, -m[1].length).slice(-1) || "")) return out;
    const pre = m[1], P = up(pre);
    let fns = (env.fns || []).filter((f) => f.startsWith(P)).sort().slice(0, 8);
    if (fns.length === 1 && fns[0] === P && text[caret] === "(") fns = [];
    const items = fns.map((f) => ({ t: "fn", v: f })), more = [], seen = new Set();
    const add = (o) => { const k = up(o.v); if (!seen.has(k) && more.length < 6) { seen.add(k); more.push(o); } };
    for (const [k, def] of [...(env.names || [])].sort((x, y) => String(x[0]).localeCompare(String(y[0])))) if (up(k).startsWith(P) && up(k) !== P) add({ t: "nm", v: String(k), d: "이름" + (def ? " " + def : "") });
    for (const t of env.tables || []) if (up(t.name).startsWith(P) && up(t.name) !== P) add({ t: "tb", v: String(t.name), d: "표" + (t.ref ? " " + t.ref : "") });
    for (const t of env.tabs || []) if (t !== env.curTab && up(t).startsWith(P)) add({ t: "tab", v: tabRef(t) + "!", d: "탭" });
    out.items = items.concat(more);
    if (out.items.length) { out.mode = "fn"; out.from = caret - pre.length; }
    return out;
  }
  /** 후보 넣기 → {text, caret}. 함수는 이름( (뒤에 ( 가 이미 있으면 하나만) · 열 이름 뒤에 ] 가 이미 있으면 하나만 */
  function applyPick(text, caret, from, item) {
    let ins = item.v, tail = text.slice(caret);
    if (item.t === "fn") { ins += "("; tail = tail.replace(/^\(/, ""); }
    if (item.t === "col" && ins.endsWith("]") && tail[0] === "]") tail = tail.slice(1);
    if (item.t === "tab" && ins.endsWith("!") && tail[0] === "!") tail = tail.slice(1);
    return { text: text.slice(0, from) + ins + tail, caret: from + ins.length };
  }
  const API = { ARGS, VALS: V, argAt, at, scan, slotOf, sigParts, sigText, suggest, info, complete, applyPick, tabRef, colRef };
  if (typeof module === "object" && module.exports) module.exports = API; else root.NexaFnArgs = API;
})(typeof window !== "undefined" ? window : globalThis);
