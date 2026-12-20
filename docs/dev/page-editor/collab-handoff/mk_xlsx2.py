# 시트 XLSX 2차(feat/sheet-xlsx-2 - 5513ccf 조건부 서식 · 59ff091 왕복 정리 · bc241f2 정렬 · 4d7c371 표 · a0526d8 삽입·삭제 따라가기 · 027f393 CSV/TSV · 6259ffb 연산 붙여넣기 · 이동 옵션)
#   → studio/tests/scenarios/xlsx2_test.json
#   ① 조건부 서식 '보다 큼 700' 두 규칙(채움 다름) - 앞 규칙이 이김 · 규칙 관리 ▼ 로 차례를 바꾸면 색이 바뀜(겹치지 않는 굵게는 합침) · 중지(stop)면 뒤 규칙 안 봄
#   ② 수식 규칙 =$B2>500 · 데이터 막대(음수) · 3방향 화살표 · 3색 색조 - condMap = 기대(sheet_calc.py cond_eval = sheetcalc.js condEval(node) 실측) · 화면
#   ③ 정렬 창 기준 2개(지역 오름 → 금액 내림) ④ Ctrl+L 표 → 줄무늬 · 머리 ▼ · 아래 줄 입력 = 넓어짐 · 요약 행(SUBTOTAL) · 범위로 변환(수식 = 칸 주소)
#   ⑤ 행 삽입 → print.area · titleRows · conds · tables · hiddenRows 이동 ⑥ 내보내기 › CSV(보이는 값) 요청/응답 · 원 값(API) · 가져오기 › CSV 새 탭(CP949) · /api/decks import *.csv
#   ⑦ 숫자 10 복사 → C1:C5 → Ctrl+Alt+V '연산 - 곱하기' ⑧ 이동 옵션 '수식' → ▶ 이동 ⑨ XLSX 왕복(조건부 서식 전 종류 · 표 · 숨긴 행) 완전히 같음 ⑩ 정리
#   ⑥-2 CSV › '보이는 값 - CP949' 메뉴(d41d19a) ⑨-2 요약 행 표 XLSX 표 열 totalsRowLabel · totalsRowFunction · custom(34f0065) · 형식 코드 [$-412]AM/PM · [Blue](90984f9) · CSV CP949 lost
# 덱 = zxlsx2(이 시나리오 전용 · 탭 조건 정렬 표 삽입 붙여 전종류). 서버 API 만 - Office 를 띄우지 않는다(그림 없는 통합 문서 · /api/clip-* 는 가짜 응답 - 이 PC 클립보드를 건드리지 않는다).
# 기대값(2026-12-21 실측 - 서버 · 브라우저 없이): 조건부 서식 판정 = sheet_calc.cond_eval 과 sheetcalc.js condEval(node) 이 같은 값 · CSV = sheet_csv.export_csv · parse · to_doc ·
#   XLSX = 끝 상태(FIN · sheet_calc.recalc 뒤) export_xlsx.export → sheet_import.to_doc = 탭 키 전부 같음(id · size 만 뺌).
# 쪽: P0 덱 만들기 → P1 ⓪~⑨ → P2 ⑩ 정리
#   python mk_xlsx2.py [--out <json>]
import base64
import copy
import json
import sys
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SC / "xlsx2_test.json"
DID = "zxlsx2"

# ---------------------------------------------------------------- 덱(처음 상태)
T1 = {"A1": "이름", "B1": "금액", "C1": "변화", "D1": "점수", "E1": "색조",
      "A2": "가", "A3": "나", "A4": "다", "A5": "라", "B2": 800, "B3": 300, "B4": 600, "B5": 900,
      "C2": -50, "C3": 20, "C4": 80, "C5": -10, "D2": 10, "D3": 50, "D4": 90, "D5": 70, "E2": 0, "E3": 50, "E4": 100, "E5": 25}
F = "#,##0"
T2 = {"A1": {"v": "지역", "b": True}, "B1": {"v": "금액", "b": True}, "C1": {"v": "메모", "b": True},
      "A2": "부산", "B2": {"v": 1500, "fmt": F}, "C2": "a", "A3": "서울", "B3": {"v": 2300, "fmt": F}, "C3": "b",
      "A4": "부산", "B4": {"v": 700, "fmt": F}, "C4": "c", "A5": "서울", "B5": {"v": 900, "fmt": F}, "C5": "d",
      "A6": "대구", "B6": {"v": 1200, "fmt": F}, "C6": "e"}
T3 = {"A1": "품목", "B1": "수량", "A2": "사과", "B2": 3, "A3": "배", "B3": 5, "A4": "감", "B4": 2}
T4 = {"A1": "항목", "B1": "값", "A2": "x", "B2": 1, "A3": "y", "B3": 2, "A4": "z", "B4": 3}
T4_MORE = {"print": {"area": "A1:B4", "titleRows": "1:1"}, "conds": [{"range": "B2:B4", "type": "gt", "value": 1, "style": {"fill": "#FFC7CE"}}],
           "tables": [{"name": "매출표", "ref": "A1:B4", "cols": ["항목", "값"], "style": "TableStyleLight9"}], "hiddenRows": ["4"]}
T5 = {"A1": 10, "C1": 1, "C2": 2, "C3": {"f": "=C1+C2"}, "C4": "글", "E1": {"f": "=A1*2"}}
# 조건부 서식 전 종류(sheet_xlsx_fidelity_test.py cond_check 와 같은 목록 - 왕복 대상)
st = lambda c: {"fill": c}  # noqa: E731
CONDS_ALL = [{"range": "A1:A6", "type": "gt", "value": 25, "style": {"fill": "#FF0000", "i": True, "u": True, "strike": True, "bd": "#00FF00"}, "stop": True},
             {"range": "A1:A6", "type": "notBetween", "value": 15, "value2": 45, "style": {"color": "#0000FF"}},
             {"range": "B1:B6", "type": "text", "op": "begins", "value": "가", "style": st("#FFC7CE")}, {"range": "B1:B6", "type": "text", "op": "notContains", "value": "x", "style": {"b": True}},
             {"range": "B1:B6", "type": "text", "op": "ends", "value": "라", "style": st("#FFC7CE")}, {"range": "B1:B6", "type": "text", "value": "나", "style": st("#DDEBF7")},
             {"range": "C1:C6", "type": "date", "value": "last7Days", "style": st("#C6EFCE")}, {"range": "C1:C6", "type": "date", "value": "nextMonth", "style": st("#C6EFCE")},
             {"range": "B1:B6", "type": "blank", "style": st("#EEEEEE")}, {"range": "B1:B6", "type": "noblank", "style": st("#DDDDDD")},
             {"range": "B1:B6", "type": "error", "style": st("#CCCCCC")}, {"range": "B1:B6", "type": "noerror", "style": st("#BBBBBB")},
             {"range": "A1:A6", "type": "above", "eq": True, "style": st("#AAAAAA")}, {"range": "A1:A6", "type": "below", "style": st("#999999")},
             {"range": "A1:A6", "type": "top", "value": 20, "pct": True, "style": st("#888888")}, {"range": "A1:A6", "type": "bottom", "value": 2, "style": st("#878787")},
             {"range": "B1:B6", "type": "unique", "style": st("#777777")}, {"range": "B1:B6", "type": "dup", "style": st("#767676")},
             {"range": "A1:A6", "type": "between", "value": 10, "value2": 30, "style": st("#757575")},
             {"range": "A1:A6", "type": "ge", "value": 40, "style": st("#747474")}, {"range": "A1:A6", "type": "lt", "value": 0, "style": st("#737373")},
             {"range": "A1:A6", "type": "le", "value": 10, "style": st("#727272")}, {"range": "A1:A6", "type": "eq", "value": 30, "style": st("#717171")},
             {"range": "A1:A6", "type": "ne", "value": 20, "style": st("#707070")},
             {"range": "A1:B6", "type": "formula", "value": "$A1>25", "style": st("#FFEB9C")},
             {"range": "A1:A6", "type": "scale", "colors": ["#F8696B", "#FFEB84", "#63BE7B"]}, {"range": "C1:C6", "type": "scale", "colors": ["#FFFFFF", "#63BE7B"]},
             {"range": "A1:A6", "type": "bar", "bar": {"color": "#5B9BD5", "solid": True, "neg": "#00B050"}}, {"range": "C1:C6", "type": "bar", "bar": {"color": "#638EC6"}},
             {"range": "A1:A6", "type": "icons", "icons": {"set": "3Arrows"}}, {"range": "C1:C6", "type": "icons", "icons": {"set": "5Rating", "rev": True, "only": True, "cut": [10, 30, 50, 70]}},
             {"range": "A1:A6", "type": "icons", "icons": {"set": "3TrafficLights1"}}, {"range": "C1:C6", "type": "icons", "icons": {"set": "4RedToBlack"}}]
T6 = {"A1": 10, "A2": 20, "A3": 30, "A4": 40, "A5": 50, "A6": -10, "B1": "가", "B2": "나", "B3": "가라", "C1": 46000, "C2": 46001}
DECK = {"id": DID, "title": "시트 XLSX 2", "kind": "sheet", "slides": [], "sheets": [
    {"id": "t01", "name": "조건", "cells": T1},
    {"id": "t02", "name": "정렬", "cells": T2},
    {"id": "t03", "name": "표", "cells": T3},
    {"id": "t04", "name": "삽입", "cells": T4, **T4_MORE},
    {"id": "t05", "name": "붙여", "cells": T5},
    {"id": "t06", "name": "전종류", "cells": T6, "conds": CONDS_ALL},
]}
SS = ["x2_imp", "x2_csv", "x2_tot", "x2_tot_imp"]

# ---------------------------------------------------------------- ① ② 조건부 서식 - 창으로 만드는 규칙(build() 꼴 그대로 · 새 규칙은 맨 앞)
RED = {"range": "B2:B5", "type": "gt", "value": 700, "style": {"fill": "#FFC7CE", "color": "#9C0006"}}
GREEN = {"range": "B2:B5", "type": "gt", "value": 700, "style": {"fill": "#C6EFCE", "color": "#006100", "b": True}}
FORM = {"range": "A2:A5", "type": "formula", "value": "$B2>500", "style": {"fill": "#FFEB9C", "color": "#9C5700"}}
BAR = {"range": "C2:C5", "type": "bar", "bar": {"color": "#638EC6"}}
ICON = {"range": "D2:D5", "type": "icons", "icons": {"set": "3Arrows"}}
SCALE = {"range": "E2:E5", "type": "scale", "colors": ["#F8696B", "#FFEB84", "#63BE7B"]}
REDS = {**RED, "stop": True}
C1A = [GREEN, RED]  # 두 번째로 만든 초록(굵게)이 맨 앞
C1B = [RED, GREEN]  # 규칙 관리 ▼(첫 줄을 아래로)
C1C = [REDS, GREEN]  # 빨강에 중지
C2 = [SCALE, ICON, BAR, FORM, REDS, GREEN]

# ---------------------------------------------------------------- ⑥ CSV 견본(CP949 - 한국어 엑셀이 저장한 CSV 꼴 · 바이트는 여기서 만든다)
CSV_TXT = "지역,금액,비율,날짜,코드\r\n서울,\"1,234\",12%,2026-12-20,'007\r\n부산,500,5%,2026-01-02,\"쉼표,있음\"\r\n"
CSV_B64 = base64.b64encode(CSV_TXT.encode("cp949")).decode("ascii")

# ---------------------------------------------------------------- 끝 상태(①~⑧ 뒤) - ⑨ 에서 저장본과 견준다
FIN = copy.deepcopy(DECK)
S_ = {s["id"]: s for s in FIN["sheets"]}
S_["t01"]["conds"] = copy.deepcopy(C2)
S_["t02"]["cells"] = {"A1": {"v": "지역", "b": True}, "B1": {"v": "금액", "b": True}, "C1": {"v": "메모", "b": True},
                      "A2": "대구", "B2": {"v": 1200, "fmt": F}, "C2": "e", "A3": "부산", "B3": {"v": 1500, "fmt": F}, "C3": "a",
                      "A4": "부산", "B4": {"v": 700, "fmt": F}, "C4": "c", "A5": "서울", "B5": {"v": 2300, "fmt": F}, "C5": "b",
                      "A6": "서울", "B6": {"v": 900, "fmt": F}, "C6": "d"}
S_["t03"]["cells"].update({"A5": "귤", "B5": 4, "A6": "요약", "B6": {"f": "=SUBTOTAL(109,$B$2:$B$5)", "v": 14}})
# 표 탭 filter 없음 - 요약 행을 켠 표를 범위로 바꾸면 표가 건 필터(요약 행을 뺀 A1:B5)도 지운다(cfa8d1b · tableFilterOwned)
S_["t04"].update({"cells": {"A1": "항목", "B1": "값", "A2": "x", "B2": 1, "A4": "y", "B4": 2, "A5": "z", "B5": 3},
                  "print": {"area": "A1:B5", "titleRows": "1:1"}, "conds": [{"range": "B2:B5", "type": "gt", "value": 1, "style": {"fill": "#FFC7CE"}}],
                  "tables": [{"name": "매출표", "ref": "A1:B5", "cols": ["항목", "값"], "style": "TableStyleLight9"}], "hiddenRows": ["5"]})
S_["t05"]["cells"] = {"A1": 10, "C1": 10, "C2": 20, "C3": {"f": "=(C1+C2)*10", "v": 300}, "C4": "글", "C5": 0, "E1": {"f": "=A1*2", "v": 20}}
CSV_CELLS = {"A1": "지역", "B1": "금액", "C1": "비율", "D1": "날짜", "E1": "코드", "A2": "서울", "B2": {"v": 1234, "fmt": "#,##0"}, "C2": {"v": 0.12, "fmt": "0%"},
             "D2": {"v": 46376, "fmt": "yyyy-mm-dd"}, "E2": "007", "A3": "부산", "B3": 500, "C3": {"v": 0.05, "fmt": "0%"}, "D3": {"v": 46024, "fmt": "yyyy-mm-dd"}, "E3": "쉼표,있음"}  # sheet_csv.parse 실측
CSV_WARN = ["UTF-8 이 아니어서 CP949(한국어 엑셀 CSV)로 읽었다 - 글자가 깨졌으면 UTF-8 로 저장해 다시 가져오세요"]
CSV_SHOWN = "지역,금액,메모\r\n대구,\"1,200\",e\r\n부산,\"1,500\",a\r\n부산,700,c\r\n서울,\"2,300\",b\r\n서울,900,d\r\n"  # export_csv 실측(앞에 UTF-8 BOM)
CSV_RAW = "지역,금액,메모\r\n대구,1200,e\r\n부산,1500,a\r\n부산,700,c\r\n서울,2300,b\r\n서울,900,d\r\n"
FIN["sheets"].append({"id": "t07", "name": "견본", "cells": copy.deepcopy(CSV_CELLS)})  # ⑥ 가져오기 › CSV 새 탭(id 는 편집기가 정한다 - 견주지 않음)
FIN_KEYS = ["name", "cells", "conds", "tables", "print", "hiddenRows", "filter"]  # ⑨ 저장본 = 끝 상태 투영(칸은 {v} 꼴로 맞춰 견준다)

# 조건부 서식 판정 기대(sheet_calc.cond_eval = sheetcalc.js condEval(node) 실측 - 탭 조건 · 행 100 열 26)
BG = {"fill": "#C6EFCE", "color": "#006100", "b": True}
RB = {"fill": "#FFC7CE", "color": "#9C0006"}
CM1A = {"B2": BG, "B5": BG}
CM1B = {"B2": {**RB, "b": True}, "B5": {**RB, "b": True}}
CM1C = {"B2": RB, "B5": RB}
YF = {"color": "#9C5700", "fill": "#FFEB9C"}
A_ = 0.38461538461538464
CM2 = {"A2": YF, "A4": YF, "A5": YF, "B2": RB, "B5": RB,
       "C2": {"cfBar": {"a": 0, "b": A_, "c": "#FF0000"}}, "C3": {"cfBar": {"a": A_, "b": 0.5384615384615384, "c": "#638EC6"}},
       "C4": {"cfBar": {"a": A_, "b": 1, "c": "#638EC6"}}, "C5": {"cfBar": {"a": 0.3076923076923077, "b": A_, "c": "#FF0000"}},
       "D2": {"cfIcon": {"set": "3Arrows", "i": 0}}, "D3": {"cfIcon": {"set": "3Arrows", "i": 1}}, "D4": {"cfIcon": {"set": "3Arrows", "i": 2}}, "D5": {"cfIcon": {"set": "3Arrows", "i": 2}},
       "E2": {"fill": "#F8696B"}, "E3": {"fill": "#E0E282"}, "E4": {"fill": "#63BE7B"}, "E5": {"fill": "#FDC07C"}}
# ---------------------------------------------------------------- ⑥-2 · ⑨-2 (0.26.36 34f0065 · 90984f9 · d41d19a) - 요약 행 표 XLSX · 형식 코드 · CSV CP949
# 기대값(2026-12-21 실측 - 서버 · 브라우저 · OS 임시 폴더 없이): 아래 TOT 를 export_xlsx._export(xlsxwriter in_memory · macros 끔) → zip 의 xl/tables/table1.xml ·
#   xl/styles.xml numFmt · sheet_import.to_doc(asset_root 없음) · sheet_csv.export_csv(encoding cp949) 로 읽은 값. ⑥-2 바이트 = CSV_SHOWN.encode("cp949")(export_csv 실측과 같음).
TID = "zxlsx2t"
TOT_CELLS = {"A1": "품목", "B1": "수량", "C1": "금액", "A2": "사과", "B2": 3, "C2": 300, "A3": "배", "B3": 5, "C3": 500, "A4": "감", "B4": 2, "C4": 200,
             "A5": "합계", "B5": {"f": "=SUBTOTAL(109,판매[수량])", "v": 10}, "C5": {"f": "=SUM(판매[금액])*2", "v": 2000},
             "E1": {"v": 0.5625, "fmt": "[$-412]AM/PM h:mm"}, "E2": {"v": 0.5625, "fmt": "오전/오후 h:mm"}, "E3": {"v": -3, "fmt": '[파랑]0;[빨강]0;"영"'}, "E4": "웃음😀"}
TOT_TB = [{"name": "판매", "ref": "A1:C5", "cols": ["품목", "수량", "금액"], "style": "TableStyleMedium2", "totals": True}]
TOT = {"id": TID, "title": "요약 행 표", "kind": "sheet", "slides": [], "sheets": [{"id": "t1", "name": "요약", "cells": TOT_CELLS, "tables": TOT_TB}]}
TOT_TC = ['<tableColumn id="1" name="품목" totalsRowLabel="합계"/>', '<tableColumn id="2" name="수량" totalsRowFunction="sum"/>',
          '<tableColumn id="3" name="금액" totalsRowFunction="custom"><totalsRowFormula>SUM(판매[금액])*2</totalsRowFormula></tableColumn>']
TOT_NF = ["[$-412]AM/PM h:mm", "[Blue]0;[Red]0;&quot;영&quot;"]  # styles.xml formatCode(XML 그대로) - E1 · E2 가 같은 코드 하나 · [파랑]/[빨강] → [Blue]/[Red]
TOT_IMP = {k: v for k, v in TOT_CELLS.items()}
TOT_IMP.update({"E2": {"v": 0.5625, "fmt": "[$-412]AM/PM h:mm"}, "E3": {"v": -3, "fmt": '[Blue]0;[Red]0;"영"'}})
TOT_CSV = "품목,수량,금액,,오후 1:30\r\n사과,3,300,,오후 1:30\r\n배,5,500,,3\r\n감,2,200,,웃음?\r\n합계,10,2000,,\r\n"  # CP949 - 😀 → ? (lost 1)
CP949_ITEM = "보이는 값 - CP949 (한국어 ANSI .csv)"
DMENU = ['필터 켜기 (Ctrl+Shift+L)', '필터 지우기(모든 조건)', '다시 적용', '정렬…', '중복된 항목 제거…', '텍스트 나누기…(한 열 → 여러 열)', '숨기기›', '표›', '그룹›',
         '데이터 유효성 검사…', '드롭다운 목록 만들기·고치기…', '유효성 지우기(고른 범위)', '이동 옵션…', '조건부 서식›']


def jd(o):
    return json.dumps(o, ensure_ascii=False)


def sub(js, **kw):
    for k, v in kw.items():
        js = js.replace("__" + k + "__", v if isinstance(v, str) and k.startswith("S_") else jd(v))
    return js


def pc(c):
    return c if isinstance(c, dict) else {"v": c}


def proj(d):  # 끝 상태 투영(FIN_KEYS · 칸 {v} 꼴)
    res = []
    for s in d["sheets"]:
        t = {k: s[k] for k in FIN_KEYS if k in s and k != "cells"}
        t["cells"] = {k: pc(c) for k, c in s["cells"].items()}
        res.append(t)
    return res


MAKE = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id+'?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const a=await put(__DID__,__DECK__);
for (const k of __SS__) sessionStorage.removeItem(k); localStorage.removeItem('sheetZoom-'+__DID__); localStorage.removeItem('nexa-clip');
return a===200||'put '+a;"""
MAKE = sub(MAKE, DID=DID, DECK=DECK, SS=SS)

# 공용 - 모든 단계 앞에 붙인다(mk_xlsxfid 와 같은 도우미 + 조건부 서식 창 · 가짜 클립보드 · /api/clip-* 가짜 응답 · 내보내기/가져오기 요청 기록)
PRE = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&q('#xData')&&document.body.dataset.ready==='1',15000);
const N=NexaSheet, X=N.x, S=N.S, ED=()=>X.ED(), XX=NexaSheetX, DID=__DID__;
const SK=(o)=>Array.isArray(o)?o.map(SK):o&&typeof o==='object'?Object.keys(o).sort().reduce((a,k)=>(a[k]=SK(o[k]),a),{}):o; const JK=(o)=>J(SK(o));
const TI=(id)=>S.deck.sheets.findIndex(s=>s.id===id);
const SH=(id)=>S.deck.sheets[id?TI(id):S.ti];
const raw=(k,id)=>{const s=SH(id); const c=s&&s.cells[k]; return c===undefined?null:c;};
const V=(k,id)=>{const c=raw(k,id); return c&&typeof c==='object'?(c.v===undefined?null:c.v):c;};
const PC=(c)=>c&&typeof c==='object'?c:{v:c};
const PCS=(cs)=>{const o={}; for(const k of Object.keys(cs||{})) o[k]=PC(cs[k]); return o;};
const rc=(k)=>{const m=k.match(/^([A-Z])(\d+)$/); return [+m[2]-1, m[1].charCodeAt(0)-65];};
const td=(k)=>{const [r,c]=rc(k); return q('#grid td[data-r="'+r+'"][data-c="'+c+'"]');};
const CV=(k)=>{const e=td(k); return e&&e.querySelector('.cv');};
const CS=(e)=>e?getComputedStyle(e):{};
const bg=(k)=>CS(td(k)).backgroundColor;
const KD=(t,key,o)=>{const ev=new KeyboardEvent('keydown',{key,bubbles:true,cancelable:true,composed:true,...(o||{})}); (t||document.activeElement||document.body).dispatchEvent(ev); return ev;};
const tab=async(id)=>{ const i=TI(id); if(S.ti!==i){ X.switchTab(i); await until(()=>X.sheet().id===id,5000); await w(300); } return X.sheet().id===id; };
const sel=async(k)=>{ if(S.edit) X.endEdit(true); const [r,c]=rc(k); X.selectCell(r,c); await w(150); };
const away=async()=>{ if(S.edit) X.endEdit(true); X.selectCell(9,6); await w(250); };
const put=async(k,t)=>{ await sel(k); X.startEdit('enter',t); await w(80); KD(ED(),'Enter'); await w(350); };
const saved=async()=>{ await until(()=>!S.dirty,10000); await w(300); return !S.dirty; };
const srv=async(id)=>await (await fetch('/api/deck/'+(id||DID),{cache:'no-store'})).json();
const post=async(u,b)=>await (await fetch(u,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b||{})})).json();
const TOAST=()=>{const t=q('#toast'); return t?t.textContent:null;};
const clrT=()=>{const t=q('#toast'); if(t){ t.textContent=''; t.classList.remove('show'); }};
const closeM=()=>qa('.menu').forEach(m=>m.remove());
const lastMenu=()=>{const ms=qa('.menu:not(.nx-color)'); return ms[ms.length-1]||null;};
const MENU=()=>{const m=lastMenu(); return m?[...m.querySelectorAll('button[data-i]')].map(b=>b.textContent):null;};
const MBTN=(t)=>{const m=lastMenu(); return m?[...m.querySelectorAll('button[data-i]')].find(b=>b.textContent.replace(/^✓ /,'').replace(/›$/,'')===t)||null:null;};
const MCLICK=async(t)=>{const b=MBTN(t); if(b) b.click(); await w(250); return !!b;};
const dataM=async()=>{ closeM(); if(S.edit) X.endEdit(true); q('#xData').click(); await w(250); return MENU(); };
const CM=(id)=>{const m=XX.condMap(SH(id)); const o={}; if(m) for(const [k,v] of m){ const r=Math.floor(k/4096), c=k%4096; if(r<10&&c<10) o[String.fromCharCode(65+c)+(r+1)]=v; } return o;};
const CFD=async(g,fn)=>{ X.selectRange(g); await w(150); await dataM(); await MCLICK('조건부 서식'); const sub=MENU(); await MCLICK('새 규칙…'); await w(250); const d=q('.cfDlg'); if(!d) return {sub,ok:false};
  const k=(x)=>d.querySelector('[data-k="'+x+'"]'), ch=(el)=>el.dispatchEvent(new Event('change',{bubbles:true})), inp=(el,v)=>{ el.value=v; el.dispatchEvent(new Event('input',{bubbles:true})); };
  const head=d.querySelector('b').textContent, range=k('range').value, info=fn?fn(k,ch,inp,d):null; clrT(); d.querySelector('[data-fa="ok"]').click(); await w(400); return {sub,head,range,info,ok:!q('.cfDlg'),t:TOAST()}; };
const tap=()=>{ if(window.__x2tap) return; window.__x2tap=1; window.__X=[]; window.__W=[]; window.__rd=null;
  const R={'/api/clip-paste':{ok:false,reason:'none'},'/api/clip-sheet':{ok:false,reason:'nomatch'},'/api/clip-native':{ok:true},'/api/clip-xls':{ok:true},'/api/clip-file':{ok:false,reason:'nomatch'},'/api/clip-png':{ok:false,reason:'stub'}};
  const f0=window.fetch.bind(window);
  window.fetch=async(u,o)=>{ const s=String(u&&u.url||u); const k=Object.keys(R).find(x=>s.includes(x));
    if(k) return new Response(JSON.stringify(R[k]),{status:200,headers:{'Content-Type':'application/json'}});
    const res=await f0(u,o);
    if(o&&o.method==='POST'&&/\/api\/(export\/|decks)/.test(s)){ let j=null; try{ j=await res.clone().json(); }catch(e){} window.__X.push({u:s.replace(/^https?:\/\/[^/]+/,''),j}); }
    return res; };
  Object.defineProperty(navigator,'clipboard',{configurable:true,value:{write:async(it)=>{window.__W.push(it);},writeText:async(t)=>{window.__W.push(t);},read:async()=>window.__rd||[],readText:async()=>''}}); };
tap();
const CE=(type,dt,t)=>{const ev=new ClipboardEvent(type,{clipboardData:dt||new DataTransfer(),bubbles:true,cancelable:true}); (t||document.activeElement||document.body).dispatchEvent(ev); return ev;};
const copyEv=async(t)=>{const dt=new DataTransfer(); const ev=CE('copy',dt,t); await w(300); return {p:dt.getData('text/plain'),h:dt.getData('text/html'),pd:ev.defaultPrevented};};
""".replace("__DID__", jd(DID))

G = lambda r1, c1, r2, c2: "{r1:%d,c1:%d,r2:%d,c2:%d}" % (r1, c1, r2, c2)  # noqa: E731

# ---------------------------------------------------------------- P1
S0 = sub(r"""await tab('t01'); await saved(); const r={};
r.tabs=S.deck.sheets.map(s=>s.name); r.nx=['condMap','condDialog','condManage','condClear','sortDialog','tableCreate','tableTotals','tableToRange','tableMap','gotoSpecial','gsFind'].filter(k=>typeof XX[k]!=='function');
r.dm=await dataM(); closeM(); r.cm0=XX.condMap(SH('t01')); r.cm6=!!XX.condMap(SH('t06')); r.tb4=!!(XX.tableMap(SH('t04'))||new Map()).size;
return (J(r.tabs)===J(['조건','정렬','표','삽입','붙여','전종류'])&&!r.nx.length&&J(r.dm)===J(__DMENU__)&&r.cm0===null&&r.cm6&&r.tb4)||J(r);""", DMENU=DMENU)

# ① 새 규칙 두 개(빨강 채움 → 초록 채움 + 굵게) - 나중 것이 맨 앞(우선순위 1)
S1A = sub(r"""await tab('t01'); const u0=S.undo.length; const r={};
r.a=await CFD(__S_B25__,(k,ch,inp)=>{ const o={type:k('type').value, st:k('st').value, n:k('type').options.length, l1:k('l1').textContent, stopW:!q('.cfDlg [data-w="stopW"]').hidden}; inp(k('v1'),'700'); return o; });
r.b=await CFD(__S_B25__,(k,ch,inp)=>{ inp(k('v1'),'700'); k('st').value='1'; ch(k('st')); k('b').checked=true; ch(k('b')); return k('st').value; });
r.conds=JK(SH().conds); r.cm=JK(CM('t01')); r.du=S.undo.length-u0;
await away(); r.scr=[bg('B2'),CS(CV('B2')).color,CS(CV('B2')).fontWeight,bg('B5'),bg('B3')===bg('B2'),CS(CV('B3')).fontWeight];
return (J(r.a.sub)===J(['‹ 조건부 서식','새 규칙…','규칙 관리…','조건부 서식 지우기(고른 범위)'])&&r.a.head==='새 조건부 서식 규칙 - 조건'&&r.a.range==='B2:B5'
 &&J(r.a.info)===J({type:'gt',st:'0',n:24,l1:'값',stopW:true})&&r.a.ok&&r.a.t==='B2:B5 에 조건부 서식을 걸었습니다'&&r.b.ok&&r.b.info===''
 &&r.conds===JK(__C1A__)&&r.cm===JK(__CM1A__)&&r.du===2
 &&J(r.scr)===J(['rgb(198, 239, 206)','rgb(0, 97, 0)','700','rgb(198, 239, 206)',false,'400']))||J(r);""",
          S_B25=G(1, 1, 4, 1), C1A=C1A, CM1A=CM1A)

# ① 규칙 관리 - 첫 줄 ▼(빨강이 앞으로 → 빨강 채움 + 초록의 굵게는 합침) · 빨강 '중지' 체크(뒤 규칙 안 봄 → 굵게 없음)
S1B = sub(r"""await tab('t01'); const u0=S.undo.length; const r={}; X.selectRange(__S_B25__); await w(150);
await dataM(); await MCLICK('조건부 서식'); await MCLICK('규칙 관리…'); await w(250); const d=q('.cfMgr'); if(!d) return 'no mgr';
const rows=()=>qa('.cfMgr .cfRow'); r.head=d.querySelector('b').textContent; r.scope=d.querySelector('[data-k="scope"]').value; r.n=rows().length; r.desc=rows().map(x=>x.querySelector('.cfD').textContent);
r.dis=[rows()[0].querySelector('[data-a="up"]').disabled, rows()[1].querySelector('[data-a="down"]').disabled];
rows()[0].querySelector('[data-a="down"]').click(); await w(300); r.c1=JK(SH().conds); r.m1=JK(CM('t01'));
X.selectCell(9,6); await w(300); r.s1=[bg('B2'),CS(CV('B2')).color,CS(CV('B2')).fontWeight];
const cb=rows()[0].querySelector('[data-a="stop"]'); cb.checked=true; cb.dispatchEvent(new Event('change',{bubbles:true})); await w(300);
r.c2=JK(SH().conds); r.m2=JK(CM('t01')); r.on=rows()[0].querySelector('[data-a="stop"]').checked; r.du=S.undo.length-u0;
q('.cfMgr [data-a="close"]').click(); await w(200); r.gone=!q('.cfMgr'); await away(); r.s2=[bg('B2'),CS(CV('B2')).color,CS(CV('B2')).fontWeight,bg('B5')];
return (r.head==='조건부 서식 규칙 관리 - 조건'&&r.scope==='sel'&&r.n===2&&J(r.desc)===J(['값 > 700','값 > 700'])&&J(r.dis)===J([true,true])
 &&r.c1===JK(__C1B__)&&r.m1===JK(__CM1B__)&&J(r.s1)===J(['rgb(255, 199, 206)','rgb(156, 0, 6)','700'])
 &&r.c2===JK(__C1C__)&&r.m2===JK(__CM1C__)&&r.on&&r.du===2&&r.gone&&J(r.s2)===J(['rgb(255, 199, 206)','rgb(156, 0, 6)','400','rgb(255, 199, 206)']))||J(r);""",
          S_B25=G(1, 1, 4, 1), C1B=C1B, CM1B=CM1B, C1C=C1C, CM1C=CM1C)

# ② 수식 규칙(노랑 채움) · 데이터 막대 · 3방향 화살표 · 3색 색조 → conds 6개 · condMap = 실측 기대 · 화면
S2 = sub(r"""await tab('t01'); const r={}; const W=(x)=>q('.cfDlg [data-w="'+x+'"]');
r.f=await CFD(__S_A25__,(k,ch,inp)=>{ k('type').value='formula'; ch(k('type')); const o={l1:k('l1').textContent, hint:/\$B2>100/.test(k('hint').textContent)}; inp(k('v1'),'=$B2>500'); k('st').value='2'; ch(k('st')); return o; });
r.b=await CFD(__S_C25__,(k,ch)=>{ k('type').value='bar'; ch(k('type')); return [W('bar').hidden,W('fmt').hidden,W('stopW').hidden,W('v').hidden]; });
r.i=await CFD(__S_D25__,(k,ch)=>{ k('type').value='icons'; ch(k('type')); return [k('set').value,k('set').options.length,k('iconPv').textContent.replace(/\s/g,''),k('cutHint').textContent]; });
r.s=await CFD(__S_E25__,(k,ch)=>{ k('type').value='scale'; ch(k('type')); k('sn').value='3'; ch(k('sn')); return [W('scale').hidden,W('s1').hidden]; });
r.conds=JK(SH().conds); r.cm=JK(CM('t01'));
await away(); const ic=(k)=>{const e=CV(k)&&CV(k).querySelector('.cfi'); return e?[e.textContent,CS(e).color]:null;};
r.scr={A2:bg('A2'),A3:bg('A3')===bg('A2'),C2:/rgb\(255, 0, 0\)/.test(CS(CV('C2')).backgroundImage),C3:/rgb\(99, 142, 198\)/.test(CS(CV('C3')).backgroundImage),C3n:/rgb\(255, 0, 0\)/.test(CS(CV('C3')).backgroundImage),
 D2:ic('D2'),D3:ic('D3'),D4:ic('D4'),E2:bg('E2'),E3:bg('E3'),E4:bg('E4'),B2:bg('B2')};
return (r.f.ok&&J(r.f.info)===J({l1:'수식 =',hint:true})&&r.f.t==='A2:A5 에 조건부 서식을 걸었습니다'&&r.b.ok&&J(r.b.info)===J([false,true,true,true])
 &&r.i.ok&&J(r.i.info)===J(['3Arrows',16,'↓→↑','백분율 기준 - 낮은 값부터 33 · 67% 에서 다음 아이콘'])&&r.s.ok&&J(r.s.info)===J([false,false])
 &&r.conds===JK(__C2__)&&r.cm===JK(__CM2__)
 &&J(r.scr)===J({A2:'rgb(255, 235, 156)',A3:false,C2:true,C3:true,C3n:false,D2:['↓','rgb(224, 69, 58)'],D3:['→','rgb(242, 184, 0)'],D4:['↑','rgb(46, 160, 78)'],E2:'rgb(248, 105, 107)',E3:'rgb(224, 226, 130)',E4:'rgb(99, 190, 123)',B2:'rgb(255, 199, 206)'}))||J(r);""",
         S_A25=G(1, 0, 4, 0), S_C25=G(1, 2, 4, 2), S_D25=G(1, 3, 4, 3), S_E25=G(1, 4, 4, 4), C2=C2, CM2=CM2)

# ③ 정렬 창 - A1 에서 데이터 ▾ 정렬… → 범위 A1:C6 · 머리글(굵게) 켬 · + 기준 추가(금액) · 내림차순 → 지역 오름 → 금액 내림
S3 = sub(r"""await tab('t02'); const u0=S.undo.length; const r={}; await sel('A1'); await dataM(); await MCLICK('정렬…'); await w(250); let d=q('.sortDlg'); if(!d) return 'no dlg';
r.head=d.querySelector('b').textContent; r.hd=d.querySelector('[data-k="header"]').checked; d.querySelector('[data-s="add"]').click(); await w(150); d=q('.sortDlg');
const rows=()=>[...q('.sortDlg').querySelectorAll('.row[data-i]')];
r.lab=rows().map(x=>x.querySelector('span').textContent); r.cols=rows().map(x=>x.querySelector('[data-f="c"]').value); r.opts=[...rows()[0].querySelectorAll('[data-f="c"] option')].map(o=>o.textContent);
const ds=q('.sortDlg .row[data-i="1"] [data-f="desc"]'); ds.value='1'; ds.dispatchEvent(new Event('change',{bubbles:true})); await w(150);
r.desc=rows().map(x=>x.querySelector('[data-f="desc"]').value); clrT(); q('.sortDlg [data-s="ok"]').click(); await w(400);
r.gone=!q('.sortDlg'); r.t=TOAST(); r.cells=JK(PCS(SH().cells))===JK(PCS(__T2F__)); r.col=['A2','A3','A4','A5','A6'].map(k=>V(k)).concat(['B2','B3','B4','B5','B6'].map(k=>V(k))); r.du=S.undo.length-u0;
await away(); r.b2=CV('B2')&&CV('B2').textContent;
return (r.head==='정렬 - A1:C6'&&r.hd&&J(r.lab)===J(['정렬 기준','다음 기준'])&&J(r.cols)===J(['0','1'])&&J(r.opts)===J(['지역 (A)','금액 (B)','메모 (C)'])&&J(r.desc)===J(['0','1'])
 &&r.gone&&r.t==='A2:C6 를 기준 2개로 정렬했습니다 (첫 줄은 머리글)'&&r.cells&&r.du===1&&r.b2==='1,200')||J(r);""", T2F=S_["t02"]["cells"])

# ④ Ctrl+L 표 만들기 창(범위 A1:B4 · 머리글 · 보통 2) → tables · filter · 줄무늬(머리 #4472C4 흰 굵게 · 1·3 줄 #DAE3F3) · 머리 ▼ 2개
S4A = r"""await tab('t03'); const u0=S.undo.length; const r={}; await sel('A1'); X.focusGrid(); await w(100); r.f=document.activeElement===ED();
KD(ED(),'l',{ctrlKey:true}); await w(300); const d=q('.tblDlg'); if(!d) return J({nodlg:1,r});
r.ref=d.querySelector('[data-k="ref"]').value; r.head=d.querySelector('[data-k="head"]').checked; r.st=(d.querySelector('input[name="tbst"]:checked')||{}).value; r.nst=qa('.tblDlg input[name="tbst"]').length;
clrT(); d.querySelector('[data-t="ok"]').click(); await w(400); r.gone=!q('.tblDlg'); r.t=TOAST(); r.tb=JK(SH().tables); r.flt=JK(SH().filter); r.du=S.undo.length-u0;
await away(); r.bg=['A1','A2','A3','A4'].map(bg); r.h=[CS(CV('A1')).color,CS(CV('A1')).fontWeight]; r.btn=qa('#grid td[data-r="0"] .flt').length;
return (r.f&&r.ref==='A1:B4'&&r.head&&r.st==='TableStyleMedium2'&&r.nst===10&&r.gone&&r.t==='A1:B4 를 표 표1 로 만들었습니다'
 &&r.tb===JK([{name:'표1',ref:'A1:B4',cols:['품목','수량'],style:'TableStyleMedium2'}])&&r.flt===JK({ref:'A1:B4'})&&r.du===1
 &&r.bg[0]==='rgb(68, 114, 196)'&&r.bg[1]==='rgb(218, 227, 243)'&&r.bg[2]!==r.bg[1]&&r.bg[3]===r.bg[1]&&J(r.h)===J(['rgb(255, 255, 255)','700'])&&r.btn===2)||J(r);"""

# ④ 아래 줄(5행) 입력 → ref A1:B5(필터도) · 데이터 ▾ 표 › 요약 행 켜기 → A6 '요약' · B6 =SUBTOTAL(109,표1[수량]) = 14 · 범위로 변환 → 표 없음 · B6 수식 = $B$2:$B$5
# (요약 행을 켠 뒤 변환하면 표가 건 필터 A1:B5(요약 행을 뺀 머리+본문)도 지운다 - cfa8d1b · 머리 ▼ 0)
S4B = sub(r"""await tab('t03'); const r={}; await put('A5','귤'); await put('B5','4'); r.ref1=SH().tables[0].ref; r.flt1=(SH().filter||{}).ref;
await sel('A2'); await dataM(); await MCLICK('표'); r.tm=MENU(); clrT(); await MCLICK('요약 행 켜기'); await w(400); r.t1=TOAST();
r.tb2=JK(SH().tables); r.a6=V('A6'); r.b6f=(raw('B6')||{}).f; await until(()=>V('B6')===14,4000); r.b6v=V('B6'); r.flt2=(SH().filter||{}).ref;
await away(); r.tot=[CS(CV('A6')).fontWeight,/inset/.test(CS(td('A6')).boxShadow)];
await sel('A2'); await dataM(); await MCLICK('표'); clrT(); await MCLICK('범위로 변환'); await w(400); r.t2=TOAST();
r.tb3=SH().tables===undefined; r.b6f2=(raw('B6')||{}).f; await until(()=>V('B6')===14,4000); r.b6v2=V('B6'); r.flt3=SH().filter||null; r.cells=JK(PCS(SH().cells))===JK(__T3F__);
await away(); r.a2=bg('A2'); r.btn=qa('#grid td[data-r="0"] .flt').length;
return (r.ref1==='A1:B5'&&r.flt1==='A1:B5'&&J(r.tm)===J(['‹ 표','표로 만들기…Ctrl+L','표 스타일›','요약 행 켜기','범위로 변환'])&&r.t1==='요약 행을 넣었습니다 - 끝 열 = SUBTOTAL(109, …)'
 &&r.tb2===JK([{name:'표1',ref:'A1:B6',cols:['품목','수량'],style:'TableStyleMedium2',totals:true}])&&r.a6==='요약'&&r.b6f==='=SUBTOTAL(109,표1[수량])'&&r.b6v===14&&r.flt2==='A1:B5'
 &&J(r.tot)===J(['700',true])&&r.t2==='표 표1 를 범위로 바꿨습니다'&&r.tb3&&r.b6f2==='=SUBTOTAL(109,$B$2:$B$5)'&&r.b6v2===14&&r.flt3===null&&r.cells&&r.a2!=='rgb(218, 227, 243)'&&r.btn===0)||J(r);""",
          T3F={k: pc(c) for k, c in S_["t03"]["cells"].items()})

# ⑤ 행 3 전체 고르고 Ctrl++ → 칸 · print.area(A1:B5) · titleRows 그대로 · conds(B2:B5) · tables(A1:B5) · hiddenRows(4 → 5) · 저장본도 같음(서버 sheet_struct)
S5 = sub(r"""await tab('t04'); const u0=S.undo.length; const r={}; await sel('A3'); X.selectRange({r1:2,c1:0,r2:2,c2:X.G.cols-1}); X.focusGrid(); await w(150);
KD(ED(),'+',{ctrlKey:true}); await w(400); const P=(s)=>JK({cells:PCS(s.cells),print:s.print,conds:s.conds,tables:s.tables,hiddenRows:s.hiddenRows});
r.loc=P(SH('t04'))===P(__T4F__); r.du=S.undo.length-u0; await saved(); const d=await srv(); r.srv=P(d.sheets.find(s=>s.id==='t04'))===P(__T4F__);
if(!r.loc||!r.srv) r.got=P(SH('t04'));
return (r.loc&&r.du===1&&r.srv)||J(r);""", T4F=S_["t04"])

# ⑥ 내보내기 › CSV 내보내기 - 지금 탭 › 보이는 값 (.csv) - 요청 주소 · 응답(ok · url · name) · 받은 바이트(BOM + 글) = sheet_csv 실측 · 원 값(API values=raw)
S6A = sub(r"""await tab('t02'); await saved(); const r={}; window.__X.length=0; const oc=HTMLAnchorElement.prototype.click, dl=[];
HTMLAnchorElement.prototype.click=function(){ if(this.download){ dl.push([this.getAttribute('href'),this.download]); return; } return oc.call(this); };
try{ closeM(); q('#exportBtn').click(); await w(250); r.m=MENU(); await MCLICK('🧾CSV 내보내기 - 지금 탭'); r.sub=MENU(); clrT(); await MCLICK('보이는 값 (.csv)'); await until(()=>dl.length>0,20000); await w(300); } finally { HTMLAnchorElement.prototype.click=oc; }
const x=window.__X.find(e=>e.u.includes('/api/export/'))||{}; r.req=x.u; r.res=x.j&&{ok:x.j.ok,url:/^\/out\/zxlsx2\.csv\?v=/.test(x.j.url||''),name:x.j.name}; r.dl=dl[0]&&[/^\/out\/zxlsx2\.csv\?v=/.test(dl[0][0]),dl[0][1]]; r.t=TOAST();
const u8=new Uint8Array(await (await fetch(x.j.url,{cache:'no-store'})).arrayBuffer()); r.bom=[...u8.slice(0,3)]; r.txt=new TextDecoder('utf-8').decode(u8.slice(3));
const rw=await post('/api/export/'+DID+'?fmt=csv&tab=t02&values=raw'); const u9=new Uint8Array(await (await fetch(rw.url,{cache:'no-store'})).arrayBuffer()); r.raw=new TextDecoder('utf-8').decode(u9.slice(3));
const has=(m,t)=>!!m&&m.includes(t);
return (has(r.m,'📊엑셀 내보내기 (.xlsx)')&&has(r.m,'🧾CSV 내보내기 - 지금 탭›')&&has(r.m,'📥가져오기›')&&['보이는 값 (.csv)','원 값 (.csv)','보이는 값 - 세미콜론 (.csv)','보이는 값 - 탭 (.tsv)','보이는 값 - CP949 (한국어 ANSI .csv)'].every(t=>has(r.sub,t))
 &&r.req==='/api/export/'+DID+'?fmt=csv&tab=t02&values=shown&delim=comma'&&J(r.res)===J({ok:true,url:true,name:'시트 XLSX 2.csv'})&&J(r.dl)===J([true,'시트 XLSX 2.csv'])&&r.t==='내보냈습니다: 시트 XLSX 2.csv'
 &&J(r.bom)===J([239,187,191])&&r.txt===__CSV_SHOWN__&&r.raw===__CSV_RAW__)||J(r);""", CSV_SHOWN=CSV_SHOWN, CSV_RAW=CSV_RAW)

# ⑥-2 내보내기 ▾ › CSV 내보내기 - 지금 탭 › '보이는 값 - CP949 (한국어 ANSI .csv)'(d41d19a) → 요청 &enc=cp949 · 응답 lost 없음(모두 CP949 글자) · 받은 바이트 = BOM 없음 + CP949(euc-kr 로 읽으면 CSV_SHOWN) · 알림
S6D = sub(r"""await tab('t02'); await saved(); const r={}; window.__X.length=0; const oc=HTMLAnchorElement.prototype.click, dl=[];
HTMLAnchorElement.prototype.click=function(){ if(this.download){ dl.push([this.getAttribute('href'),this.download]); return; } return oc.call(this); };
try{ closeM(); q('#exportBtn').click(); await w(250); await MCLICK('🧾CSV 내보내기 - 지금 탭'); r.sub=MENU(); clrT(); r.hit=await MCLICK(__ITEM__); await until(()=>dl.length>0,20000); await w(300); } finally { HTMLAnchorElement.prototype.click=oc; }
const x=window.__X.find(e=>e.u.includes('/api/export/'))||{}; r.req=x.u; r.res=x.j&&{ok:x.j.ok,url:/^\/out\/zxlsx2\.csv\?v=/.test(x.j.url||''),name:x.j.name,lost:x.j.lost===undefined?null:x.j.lost}; r.dl=dl[0]&&dl[0][1]; r.t=TOAST();
const u8=new Uint8Array(await (await fetch(x.j.url,{cache:'no-store'})).arrayBuffer()); r.head=[...u8.slice(0,3)]; r.txt=new TextDecoder('euc-kr').decode(u8);
return (r.hit&&!!r.sub&&r.sub.includes(__ITEM__)&&r.req==='/api/export/'+DID+'?fmt=csv&tab=t02&values=shown&delim=comma&enc=cp949'&&J(r.res)===J({ok:true,url:true,name:'시트 XLSX 2.csv',lost:null})
 &&r.dl==='시트 XLSX 2.csv'&&r.t==='내보냈습니다: 시트 XLSX 2.csv'&&J(r.head)===J([193,246,191])&&r.txt===__CSV_SHOWN__)||J(r);""", ITEM=CP949_ITEM, CSV_SHOWN=CSV_SHOWN)

# ⑥ 내보내기 ▾ 가져오기 › CSV · TSV 파일을 새 탭으로… (파일 고르기 = 가짜 File '견본.csv' CP949) → 요청 action csvCells · 새 탭 '견본' · 칸 = parse 실측 · 알림(쉼표 · cp949 · 경고) · 보이는 글
S6B = sub(r"""await tab('t02'); const r={}; const n0=S.deck.sheets.length; window.__X.length=0; const B=Uint8Array.from(atob(__CSV_B64__),c=>c.charCodeAt(0)); const oc=HTMLInputElement.prototype.click; let picked=0;
HTMLInputElement.prototype.click=function(){ if(this.type==='file'){ picked++; const dt=new DataTransfer(); dt.items.add(new File([B],'견본.csv',{type:'text/csv'})); this.files=dt.files; this.dispatchEvent(new Event('change')); return; } return oc.call(this); };
try{ closeM(); q('#exportBtn').click(); await w(250); await MCLICK('📥가져오기'); r.sub=MENU(); clrT(); await MCLICK('CSV · TSV 파일을 새 탭으로…'); await until(()=>S.deck.sheets.length>n0,10000); await w(500); } finally { HTMLInputElement.prototype.click=oc; }
const x=window.__X.find(e=>e.u.includes('/api/decks'))||{}; r.req=x.j&&{delim:x.j.delim,encoding:x.j.encoding,warnings:x.j.warnings,n:Object.keys(x.j.cells||{}).length};
const nt=S.deck.sheets[S.deck.sheets.length-1]; r.picked=picked; r.n=S.deck.sheets.length-n0; r.name=nt&&nt.name; r.cur=X.sheet().name; r.cells=nt&&JK(nt.cells)===JK(__CSV_CELLS__); r.t=TOAST();
await away(); r.scr=['B2','C2','D2','E2','E3'].map(k=>CV(k)&&CV(k).textContent); await saved();
return (has0(r.sub)&&r.picked===1&&r.n===1&&r.name==='견본'&&r.cur==='견본'&&r.cells&&J(r.req)===J({delim:',',encoding:'cp949',warnings:__CSV_WARN__,n:15})
 &&r.t==='견본.csv 를 새 탭으로 가져왔습니다 - 칸 15개 · 쉼표 · cp949\n'+__CSV_WARN__[0]&&J(r.scr)===J(['1,234','12%','2026-12-20','007','쉼표,있음']))||J(r);""".replace(
    "has0(r.sub)", "!!r.sub&&r.sub.includes('CSV · TSV 파일을 새 탭으로…')"), CSV_B64=CSV_B64, CSV_CELLS=CSV_CELLS, CSV_WARN=CSV_WARN)

# ⑥ 서버 경로 POST /api/decks {action: import, name: 견본.csv} → 새 시트 문서(탭 '견본' · 칸 = to_doc 실측 · 경고 CP949) → 바로 지움
S6C = sub(r"""const r={}; const im=await post('/api/decks',{action:'import',name:'견본.csv',title:'CSV 견본',data:__CSV_B64__}); const id=im&&im.id; if(id) sessionStorage.setItem('x2_csv',id);
const d=id?await srv(id):{}; r.ok=im&&im.ok; r.warn=im&&im.warnings; r.kind=d.kind; r.title=d.title; r.tabs=(d.sheets||[]).map(s=>s.name); r.cells=d.sheets&&JK(d.sheets[0].cells)===JK(__CSV_CELLS__);
if(id){ const del=await post('/api/decks',{action:'delete',id}); r.del=!!del.ok; if(r.del) sessionStorage.removeItem('x2_csv'); }
return (r.ok&&J(r.warn)===J(__CSV_WARN__)&&r.kind==='sheet'&&r.title==='CSV 견본'&&J(r.tabs)===J(['견본'])&&r.cells&&r.del)||J(r);""", CSV_B64=CSV_B64, CSV_CELLS=CSV_CELLS, CSV_WARN=CSV_WARN)

# ⑦ A1(10) 복사(copy 이벤트 - /api/clip-* 는 가짜) → C1:C5 고르고 Ctrl+Alt+V → 창의 '연산 - 곱하기'(더하기 · 빼기 · 나누기도 켬) → 숫자 ×10 · 수식 =(C1+C2)*10 = 300 · 글 그대로 · 빈 칸 0 · 실행 취소 1
S7 = sub(r"""await tab('t05'); await saved(); const u0=S.undo.length; const r={}; await sel('A1'); X.focusGrid(); ED().focus(); await w(150); const c=await copyEv(ED()); r.p=String(c.p).replace(/\r?\n$/,''); r.clip=!!S.clip;
X.selectRange(__S_C15__); ED().focus(); await w(150); window.__rd=[{types:['text/html','text/plain'],getType:async(t)=>new Blob([t==='text/html'?c.h:c.p],{type:t})}];
KD(ED(),'v',{ctrlKey:true,altKey:true,code:'KeyV'}); r.dlg=await until(()=>q('.nxc-back .nxc-dlg'),4000); await w(300);
r.items=qa('.nxc-back .nxc-list button').filter(b=>['add','sub','mul','div'].includes(b.dataset.v)).map(b=>[b.dataset.v,b.disabled,b.querySelector('b').textContent]);
const mb=q('.nxc-back .nxc-list button[data-v="mul"]'); if(mb) mb.click(); await w(700); window.__rd=null;
await until(()=>V('C3')===300,4000); r.C=JK(['C1','C2','C3','C4','C5'].map(k=>PC(raw(k)))); r.du=S.undo.length-u0; r.sel=JK(S.sel);
return (r.p==='10'&&r.clip&&!!r.dlg&&J(r.items)===J([['add',false,'연산 - 더하기'],['sub',false,'연산 - 빼기'],['mul',false,'연산 - 곱하기'],['div',false,'연산 - 나누기']])
 &&r.C===JK([{v:10},{v:20},{f:'=(C1+C2)*10',v:300},{v:'글'},{v:0}])&&r.du===1&&r.sel===J(__S_C15__))||J(r);""".replace("J(__S_C15__)", "JK({r1:0,c1:2,r2:4,c2:2})"), S_C15=G(0, 2, 4, 2))

# ⑧ A1 한 칸(= 사용한 범위 전체)에서 데이터 ▾ 이동 옵션… → '수식' → 확인 → E1 · C3(행 → 열 차례) 표시 · 막대 '수식 1/2' → ▶ 2/2(C3) → ▶ 1/2 → ✕
S8 = r"""await tab('t05'); const r={}; await sel('A1'); await dataM(); await MCLICK('이동 옵션…'); await w(250); const d=q('.gsDlg'); if(!d) return 'no dlg';
r.head=d.querySelector('b').textContent; r.kinds=qa('.gsDlg input[name="gsk"]').map(x=>x.value); r.t0=d.querySelector('[data-w="types"]').hidden;
const f=d.querySelector('input[name="gsk"][value="formula"]'); f.checked=true; f.dispatchEvent(new Event('change',{bubbles:true})); r.t1=d.querySelector('[data-w="types"]').hidden;
d.querySelector('[data-g="ok"]').click(); await w(400); const bar=()=>{const s=q('#gsBar span'); return s?s.textContent:null;}, nx=async(g)=>{ q('#gsBar [data-gs="'+g+'"]').dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true})); await w(300); };
r.a=[S.cur.r,S.cur.c,bar(),qa('#grid td.gsp').length]; await nx('n'); r.b=[S.cur.r,S.cur.c,bar()]; await nx('n'); r.c=[S.cur.r,S.cur.c,bar()]; await nx('x'); r.x=[!q('#gsBar'),qa('#grid td.gsp').length];
return (r.head==='이동 옵션 - 사용한 범위 전체'&&J(r.kinds)===J(['blank','formula','const','cond','dv'])&&r.t0===true&&r.t1===false
 &&J(r.a)===J([0,4,'이동 옵션 - 수식 1/2',2])&&J(r.b)===J([2,2,'이동 옵션 - 수식 2/2'])&&J(r.c)===J([0,4,'이동 옵션 - 수식 1/2'])&&J(r.x)===J([true,0]))||J(r);"""

# ⑨ 끝 상태(화면 · 저장본) = ①~⑧ 기대(투영) / POST /api/export → POST /api/decks import → 경고 없음 · 가져온 탭 = 저장본 탭 완전히 같음(id · size 만 뺌 · 칸 {v} 꼴) → 가져온 문서 지움
S9 = sub(r"""const EF=__EF__, FK=__FK__; const r={};
const PT=(s)=>{const x={}; for(const k of FK) if(k!=='cells'&&s[k]!==undefined) x[k]=s[k]; x.cells=PCS(s.cells); return x;};
const FT=(s)=>{const x={}; for(const k of Object.keys(s)) if(k!=='id'&&k!=='size') x[k]=s[k]; x.cells=PCS(s.cells); return x;};
const diff=(a,b)=>{const out=[]; for(let i=0;i<Math.max(a.length,b.length);i++){ const x=a[i]||{}, y=b[i]||{}; for(const k of new Set([...Object.keys(x),...Object.keys(y)])){ if(k==='cells'){ for(const c of new Set([...Object.keys(x.cells||{}),...Object.keys(y.cells||{})])) if(JK((x.cells||{})[c])!==JK((y.cells||{})[c])) out.push(i+'.'+c+' '+J((x.cells||{})[c])+' ≠ '+J((y.cells||{})[c])); } else if(JK(x[k])!==JK(y[k])) out.push(i+'.'+k+' '+J(x[k])+' ≠ '+J(y[k])); } } return out;};
const b64=(buf)=>{ const u=new Uint8Array(buf); let s=''; for(let i=0;i<u.length;i+=0x8000) s+=String.fromCharCode.apply(null,u.subarray(i,i+0x8000)); return btoa(s); };
await tab('t01'); await saved(); const sv=await srv(); r.dl=diff(S.deck.sheets.map(PT),EF); r.ds=diff(sv.sheets.map(PT),EF);
const ex=await post('/api/export/'+DID); if(!ex.ok||!ex.url) return J({ex,r});
const buf=await (await fetch(ex.url,{cache:'no-store'})).arrayBuffer();
const im=await post('/api/decks',{action:'import',name:DID+'.xlsx',title:'XLSX 2 왕복',data:b64(buf)}); const id=im&&im.id; if(id) sessionStorage.setItem('x2_imp',id); const d=id?await srv(id):{};
r.url=ex.url; r.imOk=im&&im.ok; r.warn=im&&im.warnings; r.kind=d.kind; r.di=diff((d.sheets||[]).map(FT),sv.sheets.map(FT)); r.names=(d.sheets||[]).map(s=>s.name);
r.c6=JK(((d.sheets||[])[5]||{}).conds)===JK(__CALL__); r.t4=JK(((d.sheets||[])[3]||{}).tables); r.h4=J(((d.sheets||[])[3]||{}).hiddenRows);
if(id){ const del=await post('/api/decks',{action:'delete',id}); r.del=!!del.ok; if(r.del) sessionStorage.removeItem('x2_imp'); }
return (!r.dl.length&&!r.ds.length&&/\.xlsx(\?|$)/.test(r.url)&&r.imOk&&r.kind==='sheet'&&Array.isArray(r.warn)&&!r.warn.length&&!r.di.length&&J(r.names)===J(['조건','정렬','표','삽입','붙여','전종류','견본'])
 &&r.c6&&r.t4===JK([{name:'매출표',ref:'A1:B5',cols:['항목','값'],style:'TableStyleLight9'}])&&r.h4===J(['5'])&&r.del)||J(r);""",
         EF=proj(FIN), FK=FIN_KEYS, CALL=CONDS_ALL)

# ⑨-2 요약 행 표 XLSX(34f0065) · 형식 코드(90984f9) · CSV CP949 lost(d41d19a) - 따로 만든 덱 zxlsx2t(API 만 · 편집기로 열지 않음)
#   FMTS '시간 오전/오후 h:mm' 코드 = '[$-412]AM/PM h:mm' / POST /api/export/zxlsx2t → zip 을 브라우저에서 풀어 xl/tables/table1.xml 표 열 3개(totalsRowLabel · totalsRowFunction sum · custom + totalsRowFormula) ·
#   totalsRowCount 1 · styles.xml numFmt 2개 / 다시 가져오기 → 경고 없음 · 표(totals) · 칸(수식 · 값 · 형식 코드) = 실측 / CSV enc=cp949 → lost 1 · 😀 → ? → 둘 다 지움
S9B = sub(r"""const r={}; const b64=(buf)=>{ const u=new Uint8Array(buf); let s=''; for(let i=0;i<u.length;i+=0x8000) s+=String.fromCharCode.apply(null,u.subarray(i,i+0x8000)); return btoa(s); };
const unz=async(buf,want)=>{ const u=new Uint8Array(buf), dv=new DataView(buf); let e=u.length-22; while(e>=0&&dv.getUint32(e,true)!==0x06054b50) e--; if(e<0) return null;
  const n=dv.getUint16(e+10,true); let p=dv.getUint32(e+16,true); const files={}, names=[];
  for(let i=0;i<n;i++){ const m=dv.getUint16(p+10,true), cs=dv.getUint32(p+20,true), nl=dv.getUint16(p+28,true), xl=dv.getUint16(p+30,true), cl=dv.getUint16(p+32,true), lo=dv.getUint32(p+42,true);
    const name=new TextDecoder().decode(u.subarray(p+46,p+46+nl)); names.push(name);
    if(want.includes(name)){ const ln=dv.getUint16(lo+26,true), lx=dv.getUint16(lo+28,true), d=u.slice(lo+30+ln+lx,lo+30+ln+lx+cs); let b=d;
      if(m===8){ const st=new Blob([d]).stream().pipeThrough(new DecompressionStream('deflate-raw')); b=new Uint8Array(await new Response(st).arrayBuffer()); } files[name]=new TextDecoder().decode(b); }
    p+=46+nl+xl+cl; }
  return {names,files}; };
const ap=X.FMTS.find(x=>x[1]==='시간 오전/오후 h:mm'); r.ap=ap&&ap[0];
const pt=await fetch('/api/deck/'+__TID__+'?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:J(__TOT__)}); r.put=pt.status; if(pt.status===200) sessionStorage.setItem('x2_tot',__TID__);
const ex=await post('/api/export/'+__TID__); if(!ex.ok||!ex.url) return J({ex,r});
const buf=await (await fetch(ex.url,{cache:'no-store'})).arrayBuffer(); const z=await unz(buf,['xl/tables/table1.xml','xl/styles.xml']); if(!z) return 'zip 을 읽지 못함';
const tx=z.files['xl/tables/table1.xml']||'', sty=z.files['xl/styles.xml']||'';
r.tables=z.names.filter(n=>/^xl\/tables\/table\d+\.xml$/.test(n)).length; r.trc=(tx.match(/totalsRowCount="(\d+)"/)||[])[1]||null; r.tn=(tx.match(/ name="([^"]*)"/)||[])[1]||null;
r.tc=[...tx.matchAll(/<tableColumn [^>]*?(?:\/>|>.*?<\/tableColumn>)/g)].map(m=>m[0]); r.nf=[...sty.matchAll(/<numFmt numFmtId="\d+" formatCode="([^"]*)"/g)].map(m=>m[1]);
const im=await post('/api/decks',{action:'import',name:__TID__+'.xlsx',title:'요약 행 왕복',data:b64(buf)}); const id=im&&im.id; if(id) sessionStorage.setItem('x2_tot_imp',id); const d=id?await srv(id):{};
const s0=(d.sheets||[])[0]||{}; r.imOk=im&&im.ok; r.warn=im&&im.warnings; r.itb=JK(s0.tables); r.icells=JK(PCS(s0.cells))===JK(PCS(__TOT_IMP__)); if(!r.icells) r.got=s0.cells;
const cs=await post('/api/export/'+__TID__+'?fmt=csv&tab=t1&values=shown&delim=comma&enc=cp949'); r.lost=cs&&cs.lost;
const u8=new Uint8Array(await (await fetch(cs.url,{cache:'no-store'})).arrayBuffer()); r.bom=u8[0]===239; r.csv=new TextDecoder('euc-kr').decode(u8);
r.del=[]; for(const k of ['x2_tot_imp','x2_tot']){ const v=sessionStorage.getItem(k); if(v){ const dd=await post('/api/decks',{action:'delete',id:v}); r.del.push(!!dd.ok); if(dd.ok) sessionStorage.removeItem(k); } }
return (r.ap==='[$-412]AM/PM h:mm'&&r.put===200&&/\.xlsx(\?|$)/.test(ex.url)&&r.tables===1&&r.trc==='1'&&r.tn==='판매'&&J(r.tc)===J(__TC__)&&J(r.nf)===J(__NF__)
 &&r.imOk&&Array.isArray(r.warn)&&!r.warn.length&&r.itb===JK(__TB__)&&r.icells&&r.lost===1&&!r.bom&&r.csv===__CSV__&&J(r.del)===J([true,true]))||J(r);""",
          TID=TID, TOT=TOT, TC=TOT_TC, NF=TOT_NF, TOT_IMP=TOT_IMP, TB=TOT_TB, CSV=TOT_CSV)

S10 = sub(r"""const del=async(id)=>(await (await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'delete',id})})).json()).ok;
const r={}; for (const k of __SS__){ const v=sessionStorage.getItem(k); r[k]=v?await del(v):true; sessionStorage.removeItem(k); }
r.main=await del(__DID__); localStorage.removeItem('sheetZoom-'+__DID__); localStorage.removeItem('nexa-clip');
const lst=await (await fetch('/api/decks',{cache:'no-store'})).text(); r.left=lst.includes('"'+__DID__+'"')?'listed':'gone';
return (Object.values(r).filter(v=>v!=='gone').every(v=>v===true)&&r.left==='gone')||J(r);""", SS=SS, DID=DID)


def step(name, js):
    return {"name": name, "js": PRE + js}


BARE = PRE.split("\n")[0] + "\n"  # w · q · qa · J 만(시트 준비를 기다리지 않는 단계)


def bare(name, js):
    return {"name": name, "js": BARE + js}


SHEET = "/studio/sheet.html?deck=" + DID
P1 = [
    step("⓪ (준비) 탭 조건 정렬 표 삽입 붙여 전종류 · NexaSheetX condMap condDialog condManage condClear sortDialog tableCreate tableTotals tableToRange tableMap gotoSpecial gsFind · 데이터 ▾ 최상위 14개(… 정렬… · 표 › · 이동 옵션… · 조건부 서식 ›) · 조건 탭 condMap 없음 · 전종류 탭 있음 · 삽입 탭 표 스타일 있음", S0),
    step("① B2:B5 데이터 ▾ 조건부 서식 › 새 규칙… - 창 제목 '새 조건부 서식 규칙 - 조건' · 범위 B2:B5 · 조건 24종(기본 보다 큼) · 미리 정한 서식 빨강 채움 / 700 → 빨강 · 다시 700 + 초록 채움 + 굵게(직접 고르기) → conds [초록 굵게, 빨강](새 규칙이 맨 앞) · condMap B2 B5 = 초록 굵게(실측) · 화면 B2 rgb(198,239,206) 글 rgb(0,97,0) 700 · B3 없음 · 실행 취소 2", S1A),
    step("① 규칙 관리… - 고른 범위 2줄('값 > 700') · 첫 줄 ▼ → [빨강, 초록] · B2 빨강 채움 rgb(255,199,206) 글 rgb(156,0,6) + 초록의 굵게는 합침(700) / 빨강 '중지' 체크 → stop true · 굵게 없음(400) · condMap 실측과 같음 · 실행 취소 2 · 닫기", S1B),
    step("② A2:A5 수식 '=$B2>500'(노랑 채움 · 값 칸 이름 '수식 =' · 도움말) · C2:C5 데이터 막대(서식 칸 숨김) · D2:D5 아이콘 3방향 화살표(16종 · ↓→↑ · 33 · 67%) · E2:E5 3색 색조 → conds 6개 · condMap = cond_eval/condEval 실측 · 화면 A2 노랑 · C2 막대 빨강(음수) · C3 파랑 · D2 ↓ 빨강 · D3 → 노랑 · D4 ↑ 초록 · E2/E3/E4 색조 · B2 빨강 그대로", S2),
    step("③ 정렬 탭 A1 → 데이터 ▾ 정렬… - '정렬 - A1:C6' · 머리글 켬(굵게) · + 기준 추가 → 정렬 기준 지역(A) · 다음 기준 금액(B) · 열 목록 '지역 (A)' '금액 (B)' '메모 (C)' / 금액 내림차순 → 확인 → 대구 1200 · 부산 1500 · 부산 700 · 서울 2300 · 서울 900(칸 서식 #,##0 같이) · 알림 'A2:C6 를 기준 2개로 정렬했습니다 (첫 줄은 머리글)' · 실행 취소 1 · B2 보이는 글 '1,200'", S3),
    step("④ 표 탭 A1 에서 Ctrl+L → 표 만들기 창(데이터 A1:B4 · 머리글 포함 · 스타일 10개 중 보통 2) → tables [표1 A1:B4 품목 · 수량 TableStyleMedium2] · filter A1:B4 · 알림 · 화면 머리 #4472C4 흰 굵게 · 줄무늬 1 · 3 줄 #DAE3F3 · 머리 ▼ 2개", S4A),
    step("④ 아래 줄 A5 '귤' · B5 4 → 표 A1:B5(필터도) / 데이터 ▾ 표 › [표로 만들기…(끔) · 표 스타일 › · 요약 행 켜기 · 범위로 변환] 요약 행 켜기 → A6 '요약' · B6 =SUBTOTAL(109,표1[수량]) = 14 · 요약 행 굵게 · 위 선 / 범위로 변환 → 표 없음 · B6 =SUBTOTAL(109,$B$2:$B$5) = 14 · 줄무늬 없어짐 · 표가 건 필터 A1:B5 도 지워짐(filter 없음 · 머리 ▼ 0 - cfa8d1b)", S4B),
    step("⑤ 삽입 탭 행 3 전체 고르고 Ctrl++ → 칸 y z 가 4 · 5행 · print.area A1:B5 · titleRows 1:1 그대로 · conds B2:B5 · 표 매출표 A1:B5 · hiddenRows 4 → 5 · 실행 취소 1 · 저장본(서버 sheet_struct)도 같음", S5),
    step("⑥ 정렬 탭 내보내기 ▾ › CSV 내보내기 - 지금 탭 › 보이는 값 (.csv) → 요청 POST /api/export/zxlsx2?fmt=csv&tab=t02&values=shown&delim=comma · 응답 ok · /out/zxlsx2.csv · 이름 '시트 XLSX 2.csv' · 받기 · 알림 / 받은 바이트 = UTF-8 BOM + '지역,금액,메모 … 대구,\"1,200\",e …'(export_csv 실측) / values=raw = 1200 …", S6A),
    step("⑥-2 정렬 탭 내보내기 ▾ › CSV 내보내기 - 지금 탭 › '보이는 값 - CP949 (한국어 ANSI .csv)'(d41d19a) → 요청 …&delim=comma&enc=cp949 · 응답 ok · lost 없음(모두 CP949 글자) · 받기 '시트 XLSX 2.csv' · 알림 '내보냈습니다: 시트 XLSX 2.csv' / 받은 바이트 BOM 없음 · euc-kr 로 읽으면 ⑥ 의 보이는 값 CSV 와 같음", S6D),
    step("⑥ 내보내기 ▾ › 가져오기 › CSV · TSV 파일을 새 탭으로… (견본.csv · CP949 바이트) → action csvCells 응답(쉼표 · cp949 · 경고 · 칸 15) · 새 탭 '견본'으로 넘어감 · 칸 = sheet_csv.parse 실측(1,234 → #,##0 · 12% → 0% · 날짜 → yyyy-mm-dd · '007 → 글 · 따옴표 안 쉼표) · 알림 · 보이는 글", S6B),
    step("⑥ 서버 경로 POST /api/decks {action import, name 견본.csv} → 시트 문서 '견본' 한 탭 · 칸 = to_doc 실측 · 경고 CP949 한 줄 → 바로 지움", S6C),
    step("⑦ 붙여 탭 A1(10) 복사 → C1:C5 고르고 Ctrl+Alt+V → 골라 붙여넣기 창의 연산 넷(더하기 · 빼기 · 곱하기 · 나누기 켬) · '연산 - 곱하기' → C1 10 · C2 20 · C3 =(C1+C2)*10 = 300 · C4 '글' 그대로 · 빈 칸 C5 0 · 실행 취소 1 · 고른 범위 그대로", S7),
    step("⑧ 붙여 탭 A1 → 데이터 ▾ 이동 옵션… - '이동 옵션 - 사용한 범위 전체' · 빈 셀 · 수식 · 상수 · 조건부 서식 · 데이터 유효성 · 수식이면 값 종류 칸 보임 / 수식 → 확인 → E1 고름 · td.gsp 2 · 막대 '이동 옵션 - 수식 1/2' → ▶ C3 2/2 → ▶ E1 1/2 → ✕ 막대 · 표시 없음", S8),
    step("⑨ XLSX 왕복(서버 API · Office 없음) - 끝 상태(화면 · 저장본) = ①~⑧ 기대 투영 / POST /api/export/zxlsx2 → POST /api/decks import → 경고 없음 · 7탭 · 가져온 탭 = 저장본 탭 완전히 같음(조건부 서식 전 종류 33개 · 조건 탭 6개 · 표 매출표 · 숨긴 행 5 · 수식 값 · CSV 탭(필터 없음) - id · size 만 뺌) · 가져온 문서 바로 지움", S9),
]
P1.append(step("⑨-2 요약 행 표 · 형식 코드 · CSV CP949(따로 만든 덱 zxlsx2t · API 만) - FMTS '시간 오전/오후 h:mm' 코드 '[$-412]AM/PM h:mm'(90984f9) / 표 판매 A1:C5 요약 행(A5 '합계' · B5 =SUBTOTAL(109,판매[수량]) · C5 =SUM(판매[금액])*2) 내보내기 → 브라우저에서 zip 풀기 → xl/tables/table1.xml totalsRowCount 1 · 표 열 품목 totalsRowLabel '합계' · 수량 totalsRowFunction sum · 금액 custom + totalsRowFormula(34f0065 - 옛 판은 표 열에 요약이 없어 Excel 이 열지 못함) · styles.xml numFmt '[$-412]AM/PM h:mm'(옛 코드 '오전/오후 h:mm' 칸도 같은 코드) · '[Blue]0;[Red]0;\"영\"' / 다시 가져오기 → 경고 없음 · 표 totals · 칸 = 실측 / CSV enc=cp949 → lost 1 · 😀 → ?(BOM 없음) → 둘 다 지움", S9B))
P2 = [bare("⑩ 정리 - zxlsx2 와 남았으면 가져온 문서(XLSX · CSV) 지우기(휴지통) · 확대 · nexa-clip 기억 지움 · 덱 목록에 zxlsx2 없음", S10)]

doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "시트 XLSX 2 시험 시트 만들기(zxlsx2 - 탭 조건 정렬 표 삽입 붙여 전종류)", "js": MAKE}]},
    {"url": SHEET, "wait": 2500, "steps": P1},
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": P2},
]}
out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", out, sum(len(p["steps"]) for p in doc["pages"]))
