# 슬라이드 도형 2(개발 feat/slide-shapes-2 · 701e01d 도형 43종 · 513343d 선 · 0b8d7f7 로마 숫자 · f3048c9/07cd9e6 쪽 번호 필드) → studio/tests/scenarios/shapes2_test.json
#   ① 넣기 패널 - 도형 갈래 머리 6개(NexaShape.PRESET_CATS 차례) · 도형 타일 68개 · 속성 '모양' 고르기 68개 · 검색 '구름' · '순서도'(보이는 도형 타일 · 갈래) · 구름 타일 넣기 → 실행 취소
#   ② 새 도형 5종(구름 · 하트 · 순서도: 판단 · 폭발 1 · 리본)을 넣기 패널로 넣고 속성 글 칸에 글 → 글 상자(.rs-box) 위치 · 크기 = render.js 글 영역(geoPaths 프리셋 r) 실측 · 도형 상자 안
#   ③ 선 L1 속성 - 선 모양 8칸(0.26.62 부터 공용 그림 단추 NexaShape.dashRow - .nx-dash > button[data-ns=dash] · dot = sysDot 무늬라 sysDot 칸 없음) → stroke-dasharray · 선 경로 4종 → path d · 양 끝 화살촉 종류 · 크기 → 촉 모양 /
#      머리(head) 다시 고르기 → 어긋난 끝은 옛 꼴(삼각 · 크게)로 · 머리 없음 → 옛 직선(<line>)
#   ④ 글머리 - 속성 항목 'I.' · 하위 'i)' → 기호 I. i) ii) II. III. / 글 앞 'I. II. III.' 자동 감지 = 로마(기호 칸 셋) / 'I. J.' = 알파벳
#   ⑤ PPTX 내보내기 XML(prstGeom prst · prstDash · headEnd/tailEnd type · w · len · bentConnector3/curvedConnector3 · a:fld type="slidenum")
#      → 다시 가져오기(경고 없음) 2회 - 도형 이름 · 글 · 선 모양 · 경로 · 화살촉 · 글머리 marker · {page} 가 1회째에 그대로 · 2회째 = 1회째
#   ⑥ 페이지(page.html) · 시트(sheet.html) 도형 목록이 전과 같음(새 도형 없음 - kindList · 페이지 도형 메뉴 · 시트 넣기 묶음)
#   ⑦ 정리 - 덱 셋(zshapes2 · 가져온 둘) + 페이지 · 시트 지우기 · /api/decks 목록에 없음
# 기대값(EXPECT) = render.js · nexa-shape.js(node) · export_pptx.export · import_pptx.extract/to_deck(python)를 서버 없이 직접 불러 실측(--check 가 다시 대조).
# 실행: clipx_run.py shapes2_test (다른 full 검증이 5667 · testlock 을 쓰는 동안에는 돌리지 않는다)
# 정적 확인: python mk_shapes2.py --check   (NEXA_SLIDE_WORKSPACE 없으면 <저장소>/example · 임시 폴더는 tmpfiles)
#           python mk_shapes2.py --measure (실측 값을 JSON 으로 - 기대값을 다시 맞출 때)
import json
import os
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "studio" / "tests" / "scenarios" / "shapes2_test.json"
DECK, PG, SH = "zshapes2", "zshapes2pg", "zshapes2sh"
NAME_RT1, NAME_RT2 = "zshapes2-rt1.pptx", "zshapes2-rt2.pptx"

NEW5 = [("cloud", "구름 글"), ("heart", "하트 글"), ("flowChartDecision", "판단 글"), ("irregularSeal1", "폭발 글"), ("ribbon2", "리본 글")]
L1 = {"id": "L1", "type": "line", "x1": 100, "y1": 100, "x2": 400, "y2": 250, "width": 3, "color": "on-surface"}
DASH_UI = ["solid", "dash", "dot", "sysDash", "dashDot", "lgDash", "lgDashDot", "lgDashDotDot"]  # 속성 '선 모양' 단추(nexa-shape.js DASH_LIST 차례 - 0.26.62 전 studio.js LINE_DASH_KO 와 같다)
ROUTES = ["elbow", "elbowV", "curved", "curvedV"]
DASH9 = ["solid", "dash", "dot", "sysDash", "sysDot", "dashDot", "lgDash", "lgDashDot", "lgDashDotDot"]  # render.js LINE_DASHES 9종(덱에 미리 넣은 D1~D9)
LINES = [
    {"id": "L2", "type": "line", "x1": 100, "y1": 300, "x2": 400, "y2": 420, "width": 3, "color": "#1F4E79", "dash": "lgDashDot", "route": "elbow",
     "arrowStart": {"type": "stealth", "size": "sm"}, "arrowEnd": {"type": "oval", "size": "med"}, "head": "both"},
    {"id": "L3", "type": "line", "x1": 500, "y1": 100, "x2": 800, "y2": 250, "width": 3, "color": "#1F4E79", "dash": "sysDot", "route": "elbowV"},
    {"id": "L4", "type": "arrow", "x1": 500, "y1": 300, "x2": 800, "y2": 420, "width": 3, "color": "#1F4E79", "route": "curved"},
    {"id": "L5", "type": "line", "x1": 900, "y1": 100, "x2": 1200, "y2": 250, "width": 3, "color": "#1F4E79", "route": "curvedV",
     "arrowStart": {"type": "diamond", "size": "lg"}, "arrowEnd": {"type": "arrow", "size": "sm"}, "head": "both"},
] + [{"id": f"D{i + 1}", "type": "line", "x1": 900, "y1": 300 + i * 40, "x2": 1200, "y2": 300 + i * 40, "width": 3, "color": "#1F4E79",
      **({} if d == "solid" else {"dash": d})} for i, d in enumerate(DASH9)]
B1 = {"id": "b1", "type": "bullets", "x": 60, "y": 60, "w": 500, "h": 300, "size": 24, "items": [{"text": "하나", "sub": ["가", "나"]}, "둘", "셋"]}
B2 = {"id": "b2", "type": "bullets", "x": 640, "y": 60, "w": 500, "h": 200, "size": 24, "items": ["I. 첫째", "II. 둘째", "III. 셋째"]}
B3 = {"id": "b3", "type": "bullets", "x": 640, "y": 360, "w": 500, "h": 200, "size": 24, "items": ["I. 아이", "J. 제이"]}
PGT = {"id": "t1", "type": "text", "x": 60, "y": 60, "w": 600, "h": 80, "size": 24, "text": "쪽 {page} 끝"}


def deck0():
    """시나리오 첫 단계가 PUT 하는 덱 - 1 빈 장(도형 5종은 ②가 넣는다) · 2 선 · 3 글머리 · 4 쪽 번호 글"""
    return {"title": "도형 2 시험", "slides": [
        {"id": "s1", "elements": []},
        {"id": "s2", "elements": [dict(L1)] + [dict(x) for x in LINES]},
        {"id": "s3", "elements": [dict(B1), dict(B2), dict(B3)]},
        {"id": "s4", "elements": [dict(PGT)]},
    ]}


SHAPE_SIZE = {}


def _shape_size():
    """studio.js SHAPE_SIZE(넣기 기본 크기) - 없으면 160×120(shapeBase)"""
    if not SHAPE_SIZE:
        s = (ROOT / "studio" / "studio.js").read_text(encoding="utf-8")
        m = re.search(r"const SHAPE_SIZE = \{(.*?)\};", s, re.S)
        for k, w, h in re.findall(r"(\w+): \[(\d+), (\d+)\]", m.group(1)):
            SHAPE_SIZE[k] = (int(w), int(h))
    return SHAPE_SIZE


def new_shape(k, text, i):
    """studio.js shapeBase(넣기 패널 타일) + 속성 글 칸 - 덱 part 없음 = day1"""
    w, h = _shape_size().get(k, (160, 120))
    return {"id": f"n{i + 1}", "type": "shape", "shape": k, "x": round(640 - w / 2), "y": round(360 - h / 2), "w": w, "h": h,
            "fill": "day1-container", "color": "on-day1-container", "text": text, "size": 18}


def deck_final():
    """③ · ④ 뒤 덱(⑤ 내보내기의 입력) - 1장 도형 5종 + 글 · L1 머리 none(옛 꼴) · b1 marker I. · subMarker i)"""
    d = deck0()
    d["slides"][0]["elements"] = [new_shape(k, t, i) for i, (k, t) in enumerate(NEW5)]
    d["slides"][1]["elements"][0]["head"] = "none"
    d["slides"][2]["elements"][0].update(marker="I.", subMarker="i)")
    return d


# ---------------------------------------------------------------- 실측(node - render.js · nexa-shape.js)
NODE_JS = r"""const path=require("path"),fs=require("fs");
require(path.join(process.argv[2],"studio","nexa-shape.js"));
const R=require(path.join(process.argv[2],"studio","render.js")); const NS=globalThis.NexaShape;
R.setTokens({colors:{surface:"#FFFFFF",primary:"#002F7B","on-surface":"#1A1A1A"}});
globalThis.RENDER_BASE="/";
const inp=JSON.parse(fs.readFileSync(process.argv[3],"utf8"));
const GEO=(h)=>({d:[...h.matchAll(/<path d="([^"]*)"/g)].map(m=>m[1]),da:[...h.matchAll(/stroke-dasharray="([^"]*)"/g)].map(m=>m[1]),
 poly:[...h.matchAll(/<polygon points="([^"]*)"/g)].map(m=>m[1]),pl:[...h.matchAll(/<polyline points="([^"]*)"/g)].map(m=>m[1]),
 ov:[...h.matchAll(/<ellipse cx="([^"]*)" cy="([^"]*)" rx="([^"]*)" ry="([^"]*)"/g)].map(m=>m.slice(1).join(",")),line:(h.match(/<line /g)||[]).length});
const BOX=(h)=>{const m=h.match(/class="rs-box" style="position:absolute;left:([\d.-]+)px;top:([\d.-]+)px;width:([\d.-]+)px;height:([\d.-]+)px/); return m?m.slice(1).map(Number):null;};
const BUL=(h)=>({glyphs:[...h.matchAll(/class="rs-bu"[^>]*>([^<]*)</g)].map(m=>m[1]),pads:[...h.matchAll(/class="rs-p" style="[^"]*padding-left:([\d.]+)px/g)].map(m=>+m[1])});
const out={};
const cats=NS.presetCats(); out.cats=cats.map(([c,ks])=>[c,ks.length]); out.nShapes=cats.reduce((a,[,ks])=>a+ks.length,0);
out.presetIds=NS.kindList("slide","preset").map(x=>x[0]);
const tiles=cats.flatMap(([cat,ks])=>ks.map(([k,ko])=>({k,cat,kw:(ko+" "+`도형 shape ${k} ${cat}`).toLowerCase()})));
out.tileOrder=tiles.map(x=>"shape:"+x.k);
const icons=R.iconNames().map(([k,ko])=>({k:"icon:"+k,kw:(ko+" "+`아이콘 icon ${k}`).toLowerCase()}));
out.search={};
for(const t of inp.search){ const s=tiles.filter(x=>x.kw.includes(t)); out.search[t]={shapes:s.map(x=>"shape:"+x.k),cats:[...new Set(s.map(x=>x.cat))],icons:icons.filter(x=>x.kw.includes(t)).map(x=>x.k)}; }
out.page=NS.kindList("page"); out.sheet=NS.kindList("sheet"); out.pageGroups=NS.kindGroups("page"); out.names=Object.fromEntries(NS.KINDS.map(k=>[k.id,k.label]));
out.shapes={}; for(const e of inp.shapes){ const h=R.renderElement(e,1); out.shapes[e.shape]={box:BOX(h),rect:R.shapeRect(e.shape,e.w,e.h),w:e.w,h:e.h}; }
out.lines={}; for(const [nm,e] of Object.entries(inp.lines)){ const h=R.renderElement(e,1); const sv=(h.match(/<svg class="rs-svg"[\s\S]*?<\/svg>/)||[""])[0]; out.lines[nm]=GEO(sv); }
out.bul={}; for(const e of inp.bul){ out.bul[e.id]=BUL(R.renderElement(e,1)); }
fs.writeFileSync(process.argv[4],JSON.stringify(out));
"""


def line_variants():
    """③ 단계별 L1 상태(setProp 규칙 그대로) → 이름: 요소"""
    v = {}
    for d in DASH_UI:
        v["dash:" + d] = {**L1, **({} if d == "solid" else {"dash": d})}
    for r in ROUTES:
        v["route:" + r] = {**L1, "route": r}
    v["arrows"] = {**L1, "arrowStart": {"type": "stealth", "size": "sm"}, "arrowEnd": {"type": "oval", "size": "lg"}, "head": "both"}
    v["head:end"] = {**L1, "arrowEnd": {"type": "oval", "size": "lg"}, "head": "end"}
    v["head:both"] = {**L1, "arrowEnd": {"type": "oval", "size": "lg"}, "head": "both"}
    v["head:none"] = {**L1, "head": "none"}
    v["base"] = dict(L1)
    for e in LINES:
        if e["id"].startswith("D"):
            v["D:" + e.get("dash", "solid")] = dict(e)
    return v


def node_measure(d):
    import shutil
    import subprocess
    node = shutil.which("node")
    if not node:
        return None
    inp = {"search": ["구름", "순서도"], "shapes": [new_shape(k, t, i) for i, (k, t) in enumerate(NEW5)], "lines": line_variants(),
           "bul": [{**B1, "marker": "I.", "subMarker": "i)"}, B2, B3]}
    (d / "m.js").write_text(NODE_JS, encoding="utf-8", newline="\n")
    (d / "in.json").write_text(json.dumps(inp, ensure_ascii=False), encoding="utf-8", newline="\n")
    subprocess.run([node, str(d / "m.js"), str(ROOT), str(d / "in.json"), str(d / "out.json")], check=True, timeout=60, stdin=subprocess.DEVNULL)
    return json.loads((d / "out.json").read_text(encoding="utf-8"))


# ---------------------------------------------------------------- 실측(python - export_pptx · import_pptx)
def _ctx():
    os.environ.setdefault("NEXA_SLIDE_WORKSPACE", str(ROOT / "example"))
    sys.path.insert(0, str(ROOT / "studio"))
    import tmpfiles
    import import_pptx as ip
    import export_pptx as ep
    return tmpfiles, ip, ep


def xml_facts(pptx):
    """내보낸 PPTX 의 슬라이드 XML 에서 단언할 것 - 시나리오 JS(xmlFacts)와 같은 정규식"""
    with zipfile.ZipFile(pptx) as z:
        X = [z.read(f"ppt/slides/slide{k}.xml").decode("utf-8") for k in range(1, 5)]
    return {
        "prst1": re.findall(r'<a:prstGeom prst="([^"]+)"', X[0]),
        "conn": re.findall(r'<a:prstGeom prst="((?:bent|curved)Connector3)"', X[1]),
        "rot": len(re.findall(r'<a:xfrm [^>]*\brot="5400000"', X[1])),
        "dash": re.findall(r'<a:prstDash val="([^"]+)"/>', X[1]),
        "ends": [list(x) for x in re.findall(r'<a:(headEnd|tailEnd) type="([^"]+)" w="([^"]+)" len="([^"]+)"/>', X[1])],
        "fld": re.findall(r'<a:fld id="[^"]*" type="slidenum">(?:(?!</a:fld>)[\s\S])*?<a:t>([^<]*)</a:t>', X[3]),
        "runs4": re.findall(r'<a:r>(?:(?!</a:r>)[\s\S])*?<a:t>([^<]*)</a:t>', X[3]),
        "bu3": [[t, int(n) if n else None] for t, n in re.findall(r'<a:buAutoNum type="([^"]+)"(?: startAt="(\d+)")?/>', X[2])],
    }


def py_measure(d, ip, ep):
    ip.REPO = ep.REPO = d
    src = deck_final()
    rts, cur = [], src
    for k in (1, 2):
        ep.export(json.loads(json.dumps(cur)), d / f"rt{k}.pptx")
        f = d / f"rt{k}.pptx"
        doc = ip.extract(f, d / f"rt{k}")
        cur = ip.to_deck(doc, f"chk-rt{k}", d / f"rt{k}", img_dir=d / "assets" / f"rt{k}")
        rts.append((doc, cur, xml_facts(f)))
    return src, rts


KEYS = ["type", "shape", "text", "dash", "route", "arrowStart", "arrowEnd", "head", "marker", "subMarker", "start", "items", "x1", "y1", "x2", "y2"]


def summary(deck):
    """장마다 요소 요약(단언할 키만) - 시나리오 JS(sumOf)와 같은 꼴"""
    return [[{k: e[k] for k in KEYS if k in e} for e in s.get("elements") or []] for s in deck["slides"]]


def measure():
    tmpfiles, ip, ep = _ctx()
    with tmpfiles.temp_dir("shp2m") as d:
        n = node_measure(d)
        src, rts = py_measure(d, ip, ep)
        return {"node": n, "src": summary(src), "rt1": summary(rts[0][1]), "rt2": summary(rts[1][1]), "x1": rts[0][2], "x2": rts[1][2],
                "warn": [rts[0][0]["warnings"], rts[1][0]["warnings"]], "same12": _canon(rts[0][1]) == _canon(rts[1][1])}


def _canon(deck, skip=("id", "src")):
    """왕복 비교용 - 장마다 {bg, section, elements} · skip 키를 빼고 그림 경로는 파일 이름만(시나리오 canon 과 같다)"""
    def walk(v):
        if isinstance(v, dict):
            return {k: (x.split("/")[-1] if k == "image" and isinstance(x, str) else walk(x)) for k, x in v.items() if k not in skip}
        if isinstance(v, list):
            return [walk(x) for x in v]
        return v
    return walk([{"bg": s.get("bg"), "section": s.get("section"), "elements": s.get("elements") or []} for s in deck["slides"]])


# 넣기 패널 묶음 차례(studio.js insertItems - 기본 · 데이터 · 미디어 · 도형 갈래 6 · 아이콘 · 다이어그램) · 화살촉 단추(nexa-shape.js ARROW_LIST · ARROW_SIZE_LIST - 0.26.62 전 studio.js ARROW_KO · ARROW_SIZE_KO) - 제품 코드 그대로
GROUPS_HEAD, GROUPS_TAIL = ["기본", "데이터", "미디어"], ["아이콘", "다이어그램"]
ARROW_UI, ARROW_SIZE_UI = ["none", "triangle", "arrow", "stealth", "diamond", "oval"], ["sm", "med", "lg"]


def expect_from(m):
    """실측(measure) → 시나리오 기대값 X"""
    n = m["node"]
    cats = [c for c, _k in n["cats"]]
    return {
        "groups": GROUPS_HEAD + cats + GROUPS_TAIL, "cats": n["cats"], "nShapes": n["nShapes"], "tileOrder": n["tileOrder"], "presetIds": n["presetIds"],
        "search": n["search"],
        "new": {k: {"x": s["x"], "y": s["y"], "w": s["w"], "h": s["h"], "text": s["text"], "box": n["shapes"][k]["box"]}
                for k, s in ((s["shape"], s) for s in (new_shape(k, t, i) for i, (k, t) in enumerate(NEW5)))},
        "lines": n["lines"], "dashUi": DASH_UI, "dash9": DASH9, "routes": ROUTES, "arrowUi": ARROW_UI, "arrowSizeUi": ARROW_SIZE_UI,
        "bul": n["bul"], "xml1": m["x1"], "xml2": m["x2"], "src": m["src"], "rt1": m["rt1"], "rt2": m["rt2"],
        "page": n["page"], "pageMenu": ["글 상자"] + [n["names"][k] for g in n["pageGroups"] for k in g], "sheet": n["sheet"],
        "presetNames": [n["names"][k] for k in n["presetIds"]],
    }


# 기대값 - expect_from(measure()) 를 2026-12-21(c342bce = slide-shapes-2 07cd9e6 병합) 에 찍은 값(bul 은 1415120 수준별 내어쓰기 하나에 맞춤 - 2026-12-21 55d0e40). --check 가 다시 실측해 대조한다.
_EXP = r"""{
"groups":["기본","데이터","미디어","기본 도형","블록 화살표","순서도","설명선","별 및 현수막","수식 도형","아이콘","다이어그램"],
"cats":[["기본 도형",21],["블록 화살표",13],["순서도",16],["설명선",5],["별 및 현수막",8],["수식 도형",5]],
"nShapes":68,
"tileOrder":["shape:triangle","shape:rtTriangle","shape:diamond","shape:parallelogram","shape:trapezoid","shape:pentagon","shape:hexagon","shape:octagon","shape:plus","shape:can","shape:cube","shape:frame","shape:donut","shape:noSmoking","shape:heart","shape:lightningBolt","shape:moon","shape:cloud","shape:arc","shape:pie","shape:chord","shape:rightArrow","shape:leftArrow","shape:upArrow","shape:downArrow","shape:leftRightArrow","shape:chevron","shape:homePlate","shape:upDownArrow","shape:bentArrow","shape:uturnArrow","shape:stripedRightArrow","shape:notchedRightArrow","shape:rightArrowCallout","shape:flowChartProcess","shape:flowChartDecision","shape:flowChartDocument","shape:flowChartInputOutput","shape:flowChartTerminator","shape:flowChartMultidocument","shape:flowChartPredefinedProcess","shape:flowChartManualInput","shape:flowChartPreparation","shape:flowChartConnector","shape:flowChartOffpageConnector","shape:flowChartOnlineStorage","shape:flowChartMagneticDisk","shape:flowChartDelay","shape:flowChartMerge","shape:flowChartCollate","shape:callout","shape:roundCallout","shape:wedgeEllipseCallout","shape:cloudCallout","shape:borderCallout1","shape:star5","shape:star4","shape:star6","shape:star8","shape:star16","shape:irregularSeal1","shape:ribbon2","shape:wave","shape:mathPlus","shape:mathMinus","shape:mathMultiply","shape:mathDivide","shape:mathEqual"],
"presetIds":["triangle","rtTriangle","diamond","parallelogram","trapezoid","pentagon","hexagon","octagon","rightArrow","leftArrow","upArrow","downArrow","leftRightArrow","chevron","homePlate","star5","plus","callout","roundCallout","can","cube","flowChartProcess","flowChartDecision","flowChartDocument","flowChartInputOutput","upDownArrow","bentArrow","uturnArrow","stripedRightArrow","notchedRightArrow","rightArrowCallout","flowChartTerminator","flowChartMultidocument","flowChartPredefinedProcess","flowChartManualInput","flowChartPreparation","flowChartConnector","flowChartOffpageConnector","flowChartOnlineStorage","flowChartMagneticDisk","flowChartDelay","flowChartMerge","flowChartCollate","wedgeEllipseCallout","cloudCallout","borderCallout1","star4","star6","star8","star16","irregularSeal1","ribbon2","wave","frame","donut","noSmoking","heart","lightningBolt","moon","cloud","arc","pie","chord","mathPlus","mathMinus","mathMultiply","mathDivide","mathEqual"],
"search":{"구름":{"shapes":["shape:cloud","shape:cloudCallout"],"cats":["기본 도형","설명선"],"icons":[]},"순서도":{"shapes":["shape:flowChartProcess","shape:flowChartDecision","shape:flowChartDocument","shape:flowChartInputOutput","shape:flowChartTerminator","shape:flowChartMultidocument","shape:flowChartPredefinedProcess","shape:flowChartManualInput","shape:flowChartPreparation","shape:flowChartConnector","shape:flowChartOffpageConnector","shape:flowChartOnlineStorage","shape:flowChartMagneticDisk","shape:flowChartDelay","shape:flowChartMerge","shape:flowChartCollate"],"cats":["순서도"],"icons":[]}},
"new":{"cloud":{"x":540,"y":295,"w":200,"h":130,"text":"구름 글","box":[27.56,19.63,130.65,84.71]},"heart":{"x":570,"y":295,"w":140,"h":130,"text":"하트 글","box":[23.33,32.5,93.33,54.17]},"flowChartDecision":{"x":560,"y":300,"w":160,"h":120,"text":"판단 글","box":[40,30,80,60]},"irregularSeal1":{"x":560,"y":290,"w":160,"h":140,"text":"폭발 글","box":[34.27,40.96,89.44,49.37]},"ribbon2":{"x":510,"y":310,"w":260,"h":100,"text":"리본 글","box":[65,0,130,83.33]}},
"lines":{"dash:solid":{"d":[],"da":[],"poly":[],"pl":[],"ov":[],"line":1},"dash:dash":{"d":[],"da":["12 9"],"poly":[],"pl":[],"ov":[],"line":1},"dash:dot":{"d":[],"da":["3 3"],"poly":[],"pl":[],"ov":[],"line":1},"dash:sysDash":{"d":[],"da":["9 3"],"poly":[],"pl":[],"ov":[],"line":1},"dash:dashDot":{"d":[],"da":["12 9 3 9"],"poly":[],"pl":[],"ov":[],"line":1},"dash:lgDash":{"d":[],"da":["24 9"],"poly":[],"pl":[],"ov":[],"line":1},"dash:lgDashDot":{"d":[],"da":["24 9 3 9"],"poly":[],"pl":[],"ov":[],"line":1},"dash:lgDashDotDot":{"d":[],"da":["24 9 3 9 3 9"],"poly":[],"pl":[],"ov":[],"line":1},"route:elbow":{"d":["M20 20L170 20L170 170L320 170"],"da":[],"poly":[],"pl":[],"ov":[],"line":0},"route:elbowV":{"d":["M20 20L20 95L320 95L320 170"],"da":[],"poly":[],"pl":[],"ov":[],"line":0},"route:curved":{"d":["M20 20C95 20 170 57.5 170 95C170 132.5 245 170 320 170"],"da":[],"poly":[],"pl":[],"ov":[],"line":0},"route:curvedV":{"d":["M20 20C20 57.5 95 95 170 95C245 95 320 132.5 320 170"],"da":[],"poly":[],"pl":[],"ov":[],"line":0},"arrows":{"d":["M22.95 21.48L320 170"],"da":[],"poly":["20,20 26.71,20 23.22,21.61 24.02,25.37"],"pl":[],"ov":["320,170,7.5,7.5"],"line":0},"head:end":{"d":["M20 20L320 170"],"da":[],"poly":[],"pl":[],"ov":["320,170,7.5,7.5"],"line":0},"head:both":{"d":["M32.07 26.04L320 170"],"da":[],"poly":["20,20 36.77,20 30.06,33.42"],"pl":[],"ov":["320,170,7.5,7.5"],"line":0},"head:none":{"d":[],"da":[],"poly":[],"pl":[],"ov":[],"line":1},"base":{"d":[],"da":[],"poly":[],"pl":[],"ov":[],"line":1},"D:solid":{"d":[],"da":[],"poly":[],"pl":[],"ov":[],"line":1},"D:dash":{"d":[],"da":["12 9"],"poly":[],"pl":[],"ov":[],"line":1},"D:dot":{"d":[],"da":["3 3"],"poly":[],"pl":[],"ov":[],"line":1},"D:sysDash":{"d":[],"da":["9 3"],"poly":[],"pl":[],"ov":[],"line":1},"D:sysDot":{"d":[],"da":["3 3"],"poly":[],"pl":[],"ov":[],"line":1},"D:dashDot":{"d":[],"da":["12 9 3 9"],"poly":[],"pl":[],"ov":[],"line":1},"D:lgDash":{"d":[],"da":["24 9"],"poly":[],"pl":[],"ov":[],"line":1},"D:lgDashDot":{"d":[],"da":["24 9 3 9"],"poly":[],"pl":[],"ov":[],"line":1},"D:lgDashDotDot":{"d":[],"da":["24 9 3 9 3 9"],"poly":[],"pl":[],"ov":[],"line":1}},
"dashUi":["solid","dash","dot","sysDash","dashDot","lgDash","lgDashDot","lgDashDotDot"],
"dash9":["solid","dash","dot","sysDash","sysDot","dashDot","lgDash","lgDashDot","lgDashDotDot"],
"routes":["elbow","elbowV","curved","curvedV"],
"arrowUi":["none","triangle","arrow","stealth","diamond","oval"],
"arrowSizeUi":["sm","med","lg"],
"bul":{"b1":{"glyphs":["I.","i)","ii)","II.","III."],"pads":[59,61,61,59,59]},"b2":{"glyphs":["I.","II.","III."],"pads":[59,59,59]},"b3":{"glyphs":["I.","J."],"pads":[33,33]}},
"xml1":{"prst1":["cloud","heart","flowChartDecision","irregularSeal1","ribbon2"],"conn":["bentConnector3","bentConnector3","curvedConnector3","curvedConnector3"],"rot":2,"dash":["lgDashDot","sysDot","dash","sysDot","sysDash","sysDot","dashDot","lgDash","lgDashDot","lgDashDotDot"],"ends":[["headEnd","stealth","sm","sm"],["tailEnd","oval","med","med"],["tailEnd","triangle","lg","lg"],["headEnd","diamond","lg","lg"],["tailEnd","arrow","sm","sm"]],"fld":["4"],"runs4":["쪽 "," 끝"],"bu3":[["romanUcPeriod",1],["romanLcParenR",1],["romanLcParenR",2],["romanUcPeriod",2],["romanUcPeriod",3],["romanUcPeriod",1],["romanUcPeriod",2],["romanUcPeriod",3],["alphaUcPeriod",9],["alphaUcPeriod",10]]},
"xml2":{"prst1":["cloud","heart","flowChartDecision","irregularSeal1","ribbon2"],"conn":["bentConnector3","bentConnector3","curvedConnector3","curvedConnector3"],"rot":2,"dash":["lgDashDot","sysDot","dash","sysDot","sysDash","sysDot","dashDot","lgDash","lgDashDot","lgDashDotDot"],"ends":[["headEnd","stealth","sm","sm"],["tailEnd","oval","med","med"],["tailEnd","triangle","lg","lg"],["headEnd","diamond","lg","lg"],["tailEnd","arrow","sm","sm"]],"fld":["4"],"runs4":["쪽 "," 끝"],"bu3":[["romanUcPeriod",1],["romanLcParenR",1],["romanLcParenR",2],["romanUcPeriod",2],["romanUcPeriod",3],["romanUcPeriod",1],["romanUcPeriod",2],["romanUcPeriod",3],["alphaUcPeriod",9],["alphaUcPeriod",10]]},
"src":[[{"type":"shape","shape":"cloud","text":"구름 글"},{"type":"shape","shape":"heart","text":"하트 글"},{"type":"shape","shape":"flowChartDecision","text":"판단 글"},{"type":"shape","shape":"irregularSeal1","text":"폭발 글"},{"type":"shape","shape":"ribbon2","text":"리본 글"}],[{"type":"line","head":"none","x1":100,"y1":100,"x2":400,"y2":250},{"type":"line","dash":"lgDashDot","route":"elbow","arrowStart":{"type":"stealth","size":"sm"},"arrowEnd":{"type":"oval","size":"med"},"head":"both","x1":100,"y1":300,"x2":400,"y2":420},{"type":"line","dash":"sysDot","route":"elbowV","x1":500,"y1":100,"x2":800,"y2":250},{"type":"arrow","route":"curved","x1":500,"y1":300,"x2":800,"y2":420},{"type":"line","route":"curvedV","arrowStart":{"type":"diamond","size":"lg"},"arrowEnd":{"type":"arrow","size":"sm"},"head":"both","x1":900,"y1":100,"x2":1200,"y2":250},{"type":"line","x1":900,"y1":300,"x2":1200,"y2":300},{"type":"line","dash":"dash","x1":900,"y1":340,"x2":1200,"y2":340},{"type":"line","dash":"dot","x1":900,"y1":380,"x2":1200,"y2":380},{"type":"line","dash":"sysDash","x1":900,"y1":420,"x2":1200,"y2":420},{"type":"line","dash":"sysDot","x1":900,"y1":460,"x2":1200,"y2":460},{"type":"line","dash":"dashDot","x1":900,"y1":500,"x2":1200,"y2":500},{"type":"line","dash":"lgDash","x1":900,"y1":540,"x2":1200,"y2":540},{"type":"line","dash":"lgDashDot","x1":900,"y1":580,"x2":1200,"y2":580},{"type":"line","dash":"lgDashDotDot","x1":900,"y1":620,"x2":1200,"y2":620}],[{"type":"bullets","marker":"I.","subMarker":"i)","items":[{"text":"하나","sub":["가","나"]},"둘","셋"]},{"type":"bullets","items":["I. 첫째","II. 둘째","III. 셋째"]},{"type":"bullets","items":["I. 아이","J. 제이"]}],[{"type":"text","text":"쪽 {page} 끝"}]],
"rt1":[[{"type":"shape","shape":"cloud","text":"구름 글"},{"type":"shape","shape":"heart","text":"하트 글"},{"type":"shape","shape":"flowChartDecision","text":"판단 글"},{"type":"shape","shape":"irregularSeal1","text":"폭발 글"},{"type":"shape","shape":"ribbon2","text":"리본 글"}],[{"type":"line","head":"none","x1":100,"y1":100,"x2":400,"y2":250},{"type":"arrow","dash":"lgDashDot","route":"elbow","arrowStart":{"type":"stealth","size":"sm"},"arrowEnd":{"type":"oval","size":"med"},"head":"both","x1":100,"y1":300,"x2":400,"y2":420},{"type":"line","dash":"dot","route":"elbowV","head":"none","x1":500,"y1":100,"x2":800,"y2":250},{"type":"arrow","route":"curved","head":"end","x1":500,"y1":300,"x2":800,"y2":420},{"type":"arrow","route":"curvedV","arrowStart":{"type":"diamond","size":"lg"},"arrowEnd":{"type":"arrow","size":"sm"},"head":"both","x1":900,"y1":100,"x2":1200,"y2":250},{"type":"line","head":"none","x1":900,"y1":300,"x2":1200,"y2":300},{"type":"line","dash":"dash","head":"none","x1":900,"y1":340,"x2":1200,"y2":340},{"type":"line","dash":"dot","head":"none","x1":900,"y1":380,"x2":1200,"y2":380},{"type":"line","dash":"sysDash","head":"none","x1":900,"y1":420,"x2":1200,"y2":420},{"type":"line","dash":"dot","head":"none","x1":900,"y1":460,"x2":1200,"y2":460},{"type":"line","dash":"dashDot","head":"none","x1":900,"y1":500,"x2":1200,"y2":500},{"type":"line","dash":"lgDash","head":"none","x1":900,"y1":540,"x2":1200,"y2":540},{"type":"line","dash":"lgDashDot","head":"none","x1":900,"y1":580,"x2":1200,"y2":580},{"type":"line","dash":"lgDashDotDot","head":"none","x1":900,"y1":620,"x2":1200,"y2":620}],[{"type":"bullets","marker":"I.","subMarker":"i)","items":[{"text":"하나","sub":["가","나"]},"둘","셋"]},{"type":"bullets","marker":"I.","items":["첫째","둘째","셋째"]},{"type":"bullets","marker":"A.","start":9,"items":["아이","제이"]}],[{"type":"text","text":"쪽 {page} 끝"}]],
"rt2":[[{"type":"shape","shape":"cloud","text":"구름 글"},{"type":"shape","shape":"heart","text":"하트 글"},{"type":"shape","shape":"flowChartDecision","text":"판단 글"},{"type":"shape","shape":"irregularSeal1","text":"폭발 글"},{"type":"shape","shape":"ribbon2","text":"리본 글"}],[{"type":"line","head":"none","x1":100,"y1":100,"x2":400,"y2":250},{"type":"arrow","dash":"lgDashDot","route":"elbow","arrowStart":{"type":"stealth","size":"sm"},"arrowEnd":{"type":"oval","size":"med"},"head":"both","x1":100,"y1":300,"x2":400,"y2":420},{"type":"line","dash":"dot","route":"elbowV","head":"none","x1":500,"y1":100,"x2":800,"y2":250},{"type":"arrow","route":"curved","head":"end","x1":500,"y1":300,"x2":800,"y2":420},{"type":"arrow","route":"curvedV","arrowStart":{"type":"diamond","size":"lg"},"arrowEnd":{"type":"arrow","size":"sm"},"head":"both","x1":900,"y1":100,"x2":1200,"y2":250},{"type":"line","head":"none","x1":900,"y1":300,"x2":1200,"y2":300},{"type":"line","dash":"dash","head":"none","x1":900,"y1":340,"x2":1200,"y2":340},{"type":"line","dash":"dot","head":"none","x1":900,"y1":380,"x2":1200,"y2":380},{"type":"line","dash":"sysDash","head":"none","x1":900,"y1":420,"x2":1200,"y2":420},{"type":"line","dash":"dot","head":"none","x1":900,"y1":460,"x2":1200,"y2":460},{"type":"line","dash":"dashDot","head":"none","x1":900,"y1":500,"x2":1200,"y2":500},{"type":"line","dash":"lgDash","head":"none","x1":900,"y1":540,"x2":1200,"y2":540},{"type":"line","dash":"lgDashDot","head":"none","x1":900,"y1":580,"x2":1200,"y2":580},{"type":"line","dash":"lgDashDotDot","head":"none","x1":900,"y1":620,"x2":1200,"y2":620}],[{"type":"bullets","marker":"I.","subMarker":"i)","items":[{"text":"하나","sub":["가","나"]},"둘","셋"]},{"type":"bullets","marker":"I.","items":["첫째","둘째","셋째"]},{"type":"bullets","marker":"A.","start":9,"items":["아이","제이"]}],[{"type":"text","text":"쪽 {page} 끝"}]],
"page":[["rect","사각형"],["round","둥근 사각형"],["ellipse","타원"],["line","선"],["arrow","화살표"],["bracket-l","대괄호 ["],["bracket-r","대괄호 ]"],["brace-l","중괄호 {"],["brace-r","중괄호 }"]],
"pageMenu":["글 상자","사각형","둥근 사각형","타원","선","화살표","대괄호 [","대괄호 ]","중괄호 {","중괄호 }"],
"sheet":[["rect","사각형"],["round","둥근 사각형"],["ellipse","타원"],["line","선"],["arrow","화살표"]],
"presetNames":["삼각형","직각 삼각형","마름모","평행사변형","사다리꼴","오각형","육각형","팔각형","오른쪽 화살표","왼쪽 화살표","위쪽 화살표","아래쪽 화살표","좌우 화살표","갈매기형 수장","오각 화살표","별","십자형","사각형 설명선","모서리가 둥근 설명선","원기둥","정육면체","순서도: 프로세스","순서도: 판단","순서도: 문서","순서도: 데이터","상하 화살표","굽은 화살표","U자형 화살표","줄무늬 오른쪽 화살표","톱니 오른쪽 화살표","오른쪽 화살표 설명선","순서도: 종료","순서도: 다중 문서","순서도: 미리 정의된 처리","순서도: 수동 입력","순서도: 준비","순서도: 연결자","순서도: 페이지 연결자","순서도: 저장 데이터","순서도: 자기 디스크","순서도: 지연","순서도: 병합","순서도: 대조","타원형 설명선","구름 모양 설명선","선 설명선 1","별: 꼭짓점 4개","별: 꼭짓점 6개","별: 꼭짓점 8개","별: 꼭짓점 16개","폭발 1","리본","물결","액자","도넛","금지","하트","번개","달","구름","원호","부분 원","현","더하기 기호","빼기 기호","곱하기 기호","나누기 기호","등호"]
}"""
EXPECT = json.loads(_EXP) if _EXP.startswith("{") else {}  # --emit-expect 로 다시 찍어 바꾼다

# ---------------------------------------------------------------- 시나리오
H = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
const KD=(key,o,t)=>{const ev=new KeyboardEvent('keydown',{key,bubbles:true,cancelable:true,...(o||{})});(t||document).dispatchEvent(ev);return ev;};
const X=__X__;
await until(()=>window.NexaStudioLink&&window.NexaStudioLink.S&&window.NexaStudioLink.S.deck,15000);
const S=window.NexaStudioLink.S;
const goS=async(n)=>{if(!(S.id==='__DECK__'&&S.cur===n-1)){location.hash='#__DECK__/'+n; await until(()=>S.id==='__DECK__'&&S.cur===n-1&&S.deck&&S.deck.slides,10000); await w(400);}};
const SL=()=>S.deck.slides[S.cur]; const els=()=>SL().elements||[]; const EL=(id)=>els().find(e=>e.id===id);
const E=(id)=>q('#host .rs-el[data-id="'+id+'"]');
const closeM=async()=>{if(q('.menu')){KD('Escape'); await w(200); qa('.menu').forEach(m=>m.remove());}};
const esc=async()=>{await closeM(); if(S.editing&&S.editing.ed){KD('Escape',{},S.editing.ed); await w(200);} if(document.activeElement&&/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName)) document.activeElement.blur(); if(S.mode!=='edit'){KD('e'); await w(150);} KD('Escape'); await w(150); KD('Escape'); await w(150);};
const SEL=async(id)=>{await esc(); const it=q('#tab-props [data-sel="'+id+'"]'); if(!it) return false; it.click(); await w(350); return S.sel===id;};
const prop=async(k,v)=>{const i=q('#tab-props [data-k="'+k+'"]'); if(!i) return false; i.value=String(v); i.dispatchEvent(new Event('change',{bubbles:true})); await w(400); return true;};
const optsOf=(k)=>{const s=q('#tab-props select[data-k="'+k+'"]'); return s?[...s.options].map(o=>o.value):null;};
const segv=async(k,v)=>{const b=q('#tab-props .seg[data-k="'+k+'"] button[data-v="'+v+'"]'); if(!b) return false; b.click(); await w(400); return true;};
const nsOpts=(k)=>qa('#tab-props [data-nsp] button[data-ns="'+k+'"]').map(b=>b.dataset.v); const nsOn=(k)=>qa('#tab-props [data-nsp] button[data-ns="'+k+'"].on').map(b=>b.dataset.v);
const nsb=async(k,v)=>{const b=q('#tab-props [data-nsp] button[data-ns="'+k+'"][data-v="'+v+'"]'); if(!b||b.disabled) return false; b.click(); await w(400); return true;};
const undo=async()=>{await closeM(); q('#undoBtn').click(); await w(450);};
const openIns=async()=>{await closeM(); q('#addBtn').click(); return !!(await until(()=>q('#menu .insg .tile'),3000));};
const visIns=(sel)=>qa('#menu '+sel).filter(b=>b.style.display!=='none'&&(!b.closest('.insg')||b.closest('.insg').style.display!=='none'));
const GEO=(h)=>({d:[...h.matchAll(/<path d="([^"]*)"/g)].map(m=>m[1]),da:[...h.matchAll(/stroke-dasharray="([^"]*)"/g)].map(m=>m[1]),poly:[...h.matchAll(/<polygon points="([^"]*)"/g)].map(m=>m[1]),pl:[...h.matchAll(/<polyline points="([^"]*)"/g)].map(m=>m[1]),ov:[...h.matchAll(/<ellipse cx="([^"]*)" cy="([^"]*)" rx="([^"]*)" ry="([^"]*)"/g)].map(m=>m.slice(1).join(',')),line:(h.match(/<line /g)||[]).length});
const lineGeo=(id)=>{const s=E(id)&&E(id).querySelector('svg.rs-svg'); return s?GEO(s.outerHTML):null;};
const glyphs=(id)=>{const h=E(id).innerHTML; return [...h.matchAll(/class="rs-bu"[^>]*>([^<]*)</g)].map(m=>m[1]);};
const pads=(id)=>{const h=E(id).innerHTML; return [...h.matchAll(/class="rs-p" style="[^"]*padding-left:([\d.]+)px/g)].map(m=>+m[1]);};
"""

# PPTX 내보내기 · 가져오기 도우미(mk_importpptx4 와 같은 길 - ☰ › '새 덱…' › 'PowerPoint(.pptx)에서 가져오기')
IMP = r"""const MIME='application/vnd.openxmlformats-officedocument.presentationml.presentation';
const openImport=async(file)=>{const lb=q('[data-dk="list"]'); if(!lb) return 'no deck list button';
 lb.click(); await w(400); const nb=qa('.menu button').find(b=>/새 덱/.test(b.textContent)); if(!nb) return J({menu:qa('.menu button').map(b=>b.textContent.trim())});
 nb.click(); if(!await until(()=>q('.nd-back .nd-kinds button'),8000)) return 'no new-doc dialog';
 const kb=q('.nd-back .nd-kinds button.on'); if(!kb||kb.dataset.kind!=='deck'){ const d=q('.nd-back .nd-kinds [data-kind="deck"]'); if(!d) return 'no deck kind'; d.click(); }
 if(!await until(()=>q('.nd-back #ndFile')&&q('.nd-back #ndImport'),8000)) return 'no import button';
 const dt=new DataTransfer(); dt.items.add(file); const inp=q('.nd-back #ndFile'); inp.files=dt.files; inp.dispatchEvent(new Event('change',{bubbles:true})); return '';};
const watchDlg=()=>{const st={open:false,warn:''}; let on=true; const tick=()=>{if(!on) return; const ok=q('.nd-back #ndOk'); if(ok&&ok.textContent.trim()==='열기'){st.open=true; st.warn=(q('#ndErr')||{}).textContent||'';} requestAnimationFrame(tick);}; requestAnimationFrame(tick); return [st,()=>{on=false;}];};
const importNoWarn=async(file,title)=>{const id0=S.id; const [dl,stopD]=watchDlg(); const e=await openImport(file); if(e){ stopD(); return {e}; }
 const opened=await until(()=>!q('.nd-back')&&S.id&&S.id!==id0&&S.deck&&S.deck.title===title&&S.deck.slides&&S.deck.slides.length,40000);
 await w(300); stopD(); return {opened:!!opened,id:S.id,dl,err:(q('#ndErr')||{}).textContent||''};};
const getDeck=async(id)=>await (await fetch('/api/deck/'+encodeURIComponent(id),{cache:'no-store'})).json();
const exportOf=async(id)=>{const ex=await (await fetch('/api/export/'+encodeURIComponent(id),{method:'POST'})).json(); if(!ex.url) return null; const buf=new Uint8Array(await (await fetch(ex.url)).arrayBuffer()); return buf[0]===0x50&&buf[1]===0x4b?buf:null;};
const unzip=async(buf)=>{const dv=new DataView(buf.buffer); const files={}; let p=0; while(p+30<buf.length&&dv.getUint32(p,true)===0x04034b50){ const m=dv.getUint16(p+8,true), cs=dv.getUint32(p+18,true), nl=dv.getUint16(p+26,true), xl=dv.getUint16(p+28,true); const nm=new TextDecoder().decode(buf.slice(p+30,p+30+nl)); const st=p+30+nl+xl; files[nm]={m,d:buf.slice(st,st+cs)}; p=st+cs; }
 const txt=async(n)=>{const f=files[n]; if(!f) return ''; if(f.m===0) return new TextDecoder().decode(f.d); const s=new Blob([f.d]).stream().pipeThrough(new DecompressionStream('deflate-raw')); return await new Response(s).text();};
 const X=[]; for(let k=1;k<=4;k++) X.push(await txt('ppt/slides/slide'+k+'.xml')); return X;};
const all=(s,re)=>[...s.matchAll(re)];
const xmlFacts=(X)=>({prst1:all(X[0],/<a:prstGeom prst="([^"]+)"/g).map(m=>m[1]),conn:all(X[1],/<a:prstGeom prst="((?:bent|curved)Connector3)"/g).map(m=>m[1]),
 rot:all(X[1],/<a:xfrm [^>]*\brot="5400000"/g).length,dash:all(X[1],/<a:prstDash val="([^"]+)"\/>/g).map(m=>m[1]),
 ends:all(X[1],/<a:(headEnd|tailEnd) type="([^"]+)" w="([^"]+)" len="([^"]+)"\/>/g).map(m=>m.slice(1,5)),
 fld:all(X[3],/<a:fld id="[^"]*" type="slidenum">(?:(?!<\/a:fld>)[\s\S])*?<a:t>([^<]*)<\/a:t>/g).map(m=>m[1]),
 runs4:all(X[3],/<a:r>(?:(?!<\/a:r>)[\s\S])*?<a:t>([^<]*)<\/a:t>/g).map(m=>m[1]),
 bu3:all(X[2],/<a:buAutoNum type="([^"]+)"(?: startAt="(\d+)")?\/>/g).map(m=>[m[1],m[2]?+m[2]:null])});
const KEYS=__KEYS__;
const sumOf=(d)=>(d.slides||[]).map(s=>(s.elements||[]).map(e=>{const o={}; for(const k of KEYS) if(k in e) o[k]=e[k]; return o;}));
const canon=(d)=>JSON.parse(J((d.slides||[]).map(s=>({bg:s.bg??null,section:s.section??null,elements:s.elements||[]})),(k,v)=>(k==='id'||k==='src')?undefined:(k==='image'&&typeof v==='string'?v.split('/').pop():v)));
const deepDiff=(a,b,p,out)=>{if(out.length>=8) return out; if(J(a)===J(b)) return out; if(a&&b&&typeof a==='object'&&typeof b==='object'){ for(const k of new Set([...Object.keys(a),...Object.keys(b)])) deepDiff(a[k],b[k],p+'.'+k,out); return out; } out.push([p,a,b]); return out;};
"""

S1 = [
    ("① 넣기 패널(＋) - 묶음 머리 = 기본 · 데이터 · 미디어 · 도형 갈래 6(기본 도형 21 · 블록 화살표 13 · 순서도 16 · 설명선 5 · 별 및 현수막 8 · 수식 도형 5 = NexaShape.PRESET_CATS 차례) · 아이콘 · 다이어그램 / "
     "도형 타일 68개(갈래 차례 · 아이콘 = render.js 경로 path 68개)",
     r"""await goS(1); await esc(); if(!await openIns()) return 'no insert panel';
const cats=X.cats.map(c=>c[0]); const gs=qa('#menu .insg').map(g=>g.dataset.g);
const per=cats.map(c=>qa('#menu .insg[data-g="'+c+'"] .tile[data-ins^="shape:"]').length);
const tiles=qa('#menu .tile[data-ins^="shape:"]').map(t=>t.dataset.ins);
const icons=qa('#menu .tile[data-ins^="shape:"] .ic svg path').filter(p=>(p.getAttribute('d')||'').length>4).length;
const pc=NexaShape.PRESET_CATS.map(c=>c[1]); await closeM();
return (J(gs)===J(X.groups)&&J(per)===J(X.cats.map(c=>c[1]))&&J(tiles)===J(X.tileOrder)&&tiles.length===X.nShapes&&icons===X.nShapes&&J(pc)===J(cats))||J({gs,per,n:tiles.length,icons,pc});"""),
    ("  넣기 패널 검색 '구름' → 보이는 도형 타일 = 구름 · 구름 모양 설명선(갈래 기본 도형 · 설명선만 보임) / '순서도' → 순서도 갈래 16개(순서도: 프로세스 … 대조)만 · 아이콘 타일은 둘 다 없음",
     r"""await goS(1); await esc(); const cats=X.cats.map(c=>c[0]); const got={};
for(const t of Object.keys(X.search)){ if(!await openIns()) return 'no insert panel'; const inp=q('#menu .insq'); if(!inp) return 'no search box'; inp.value=t; inp.dispatchEvent(new Event('input',{bubbles:true})); await w(250);
 got[t]={shapes:visIns('.tile[data-ins^="shape:"]').map(b=>b.dataset.ins),cats:qa('#menu .insg').filter(g=>g.style.display!=='none'&&cats.includes(g.dataset.g)).map(g=>g.dataset.g),icons:visIns('.tile[data-ins^="icon:"]').map(b=>b.dataset.ins)}; await closeM(); }
return J(got)===J(X.search)||J({got,want:X.search});"""),
    ("  검색 '구름' 뒤 구름 타일 누르기 → 새 요소 type shape · shape cloud · 200×130 · 가운데(540, 295) · 고른 요소 · 속성 '모양' 고르기 = 68종(kindList('slide','preset') 차례 · 지금 값 cloud) → 실행 취소로 없어짐",
     r"""await goS(1); await esc(); const n0=els().length; if(!await openIns()) return 'no insert panel'; const inp=q('#menu .insq'); inp.value='구름'; inp.dispatchEvent(new Event('input',{bubbles:true})); await w(250);
const t=q('#menu .tile[data-ins="shape:cloud"]'); if(!t) return 'no cloud tile'; t.click(); await w(600);
const e=EL(S.sel)||{}; const c=X.new.cloud; const ok1=els().length===n0+1&&e.type==='shape'&&e.shape==='cloud'&&e.w===c.w&&e.h===c.h&&e.x===c.x&&e.y===c.y;
await until(()=>q('#tab-props select[data-k="shape"]'),3000); const op=optsOf('shape'), cur=(q('#tab-props select[data-k="shape"]')||{}).value;
await esc(); await undo(); const back=els().length===n0;
return (ok1&&J(op)===J(X.presetIds)&&cur==='cloud'&&back)||J({e,ok1,n:op&&op.length,cur,back});"""),
]
def s2():
    return [(f"② 새 도형 {i + 1}/5 {k} - 넣기 패널 타일 shape:{k} → 속성 글 칸 '{t}' → 덱 text · 글 상자(.rs-box) left/top/width/height = render.js 글 영역 "
       f"{EXPECT['new'][k]['box']}(도형 {EXPECT['new'][k]['w']}×{EXPECT['new'][k]['h']}) · 도형 상자 안(화면 사각형도) · 글 보임",
       r"""await goS(1); await esc(); const k='__K__', t='__T__', c=X.new[k]; const n0=els().length; if(!await openIns()) return 'no insert panel';
const tl=q('#menu .tile[data-ins="shape:'+k+'"]'); if(!tl) return 'no tile '+k; tl.click(); await w(600); const id=S.sel, e0=EL(id)||{};
if(els().length!==n0+1||e0.shape!==k) return J({n:els().length,e0});
if(!await prop('text',t)) return 'no text field'; await until(()=>E(id)&&E(id).querySelector('.rs-box'),3000); const e=EL(id);
const bx=E(id).querySelector('.rs-box'), st=bx?bx.getAttribute('style'):''; const m=st.match(/left:([\d.-]+)px;top:([\d.-]+)px;width:([\d.-]+)px;height:([\d.-]+)px/); const box=m?m.slice(1).map(Number):null;
const near=!!box&&box.every((v,i)=>Math.abs(v-c.box[i])<0.02), inside=!!box&&box[0]>=0&&box[1]>=0&&box[0]+box[2]<=c.w+0.01&&box[1]+box[3]<=c.h+0.01;
const R0=E(id).getBoundingClientRect(), R1=bx.getBoundingClientRect(), scr=R1.left>=R0.left-1&&R1.top>=R0.top-1&&R1.right<=R0.right+1&&R1.bottom<=R0.bottom+1;
const ids=JSON.parse(sessionStorage.getItem('s2_new')||'{}'); ids[k]=id; sessionStorage.setItem('s2_new',J(ids));
return (e.text===t&&e.w===c.w&&e.h===c.h&&near&&inside&&scr&&bx.textContent.includes(t))||J({text:e.text,w:e.w,h:e.h,box,want:c.box,inside,scr,bt:bx&&bx.textContent});""".replace("__K__", k).replace("__T__", t))
            for i, (k, t) in enumerate(NEW5)]
S3 = [
    ("③a 선 L1 속성 '선 모양' 그림 단추(.nx-dash > button[data-ns=dash] · 0.26.62 공용 dashRow) = 8종(실선 · 파선 · 점선 · 짧은 파선 · 파선-점선 · 긴 파선 · 긴 파선-점선 · 긴 파선-점선-점선) → 하나씩 누르면 덱 dash · 켜짐(.on) 그 단추 하나 · 화면 stroke-dasharray(굵기 3 배수: 12 9 · 3 3 · 9 3 …) · "
     "실선으로 돌리면 dash 키 없음 / 덱에 미리 넣은 D1~D9(LINE_DASHES 9종 - sysDot 포함) 화면 무늬",
     r"""await goS(2); if(!await SEL('L1')) return J({sel:S.sel}); const op=nsOpts('dash'); const bad=[];
for(const d of X.dashUi){ if(!await nsb('dash',d)) return 'no dash button '+d; const e=EL('L1'), g=lineGeo('L1'), on=nsOn('dash'); if((e.dash||'solid')!==d||J(on)!==J([d])||J(g)!==J(X.lines['dash:'+d])) bad.push({d,dash:e.dash,on,g}); }
await nsb('dash','solid'); const dl={}; X.dash9.forEach((d,i)=>{const g=lineGeo('D'+(i+1)); if(J(g)!==J(X.lines['D:'+d])) dl[d]=g;});
return (J(op)===J(X.dashUi)&&!bad.length&&!Object.keys(dl).length&&!('dash' in EL('L1'))&&J(lineGeo('L1'))===J(X.lines.base))||J({op,bad,dl,dash:EL('L1').dash});"""),
    ("③b L1 '선 경로' 칸 = 직선 · 꺾인 · 꺾인(세로 먼저) · 굽은 · 굽은(세로 먼저) → elbow · elbowV · curved · curvedV 마다 덱 route · 화면 path d(꺾임 50% - render.js routeGeom 실측) · 직선으로 돌리면 route 없음 · 옛 <line>",
     r"""await goS(2); if(S.sel!=='L1'&&!await SEL('L1')) return J({sel:S.sel}); const op=optsOf('route'); const bad=[];
for(const r of X.routes){ await prop('route',r); const e=EL('L1'), g=lineGeo('L1'); if(e.route!==r||J(g)!==J(X.lines['route:'+r])) bad.push({r,route:e.route,g}); }
await prop('route',''); const e=EL('L1');
return (J(op)===J(['',...X.routes])&&!bad.length&&!('route' in e)&&J(lineGeo('L1'))===J(X.lines.base))||J({op,bad,route:e.route,g:lineGeo('L1')});"""),
    ("③c L1 시작 화살촉 스텔스 · 작게 / 끝 화살촉 원 · 크게(0.26.62 공용 화살촉 단추 .nx-arrow button[data-ns=arrowStart.type …] = 없음 · 삼각형 · 열린 화살표 · 스텔스 · 마름모 · 원 / 작게 · 보통 · 크게) → 덱 arrowStart {stealth, sm} · arrowEnd {oval, lg} · "
     "head 키 없음(코드: 공용 setArrow 는 head 가 이미 있는 선만 맞춘다 - 0.26.62 전 select 길은 head both 를 적었다 · 그리기 · 내보내기는 arrowStart · arrowEnd 를 먼저 본다) · "
     "화면 촉 = 스텔스 polygon 4점 + 원 ellipse(rx 7.5) · 선 끝이 촉 안쪽까지",
     r"""await goS(2); if(S.sel!=='L1'&&!await SEL('L1')) return J({sel:S.sel}); const ot=nsOpts('arrowStart.type'), os=nsOpts('arrowEnd.size');
for(const [k,v] of [['arrowStart.type','stealth'],['arrowStart.size','sm'],['arrowEnd.type','oval'],['arrowEnd.size','lg']]) if(!await nsb(k,v)) return 'no button '+k+' '+v;
const e=EL('L1'), g=lineGeo('L1'), on=[nsOn('arrowStart.type'),nsOn('arrowStart.size'),nsOn('arrowEnd.type'),nsOn('arrowEnd.size')];
return (J(ot)===J(X.arrowUi)&&J(os)===J(X.arrowSizeUi)&&J(e.arrowStart)===J({type:'stealth',size:'sm'})&&J(e.arrowEnd)===J({type:'oval',size:'lg'})&&!('head' in e)&&J(on)===J([['stealth'],['sm'],['oval'],['lg']])&&J(g)===J(X.lines.arrows))||J({ot,os,a:e.arrowStart,b:e.arrowEnd,head:e.head,on,g});"""),
    ("③d L1 머리(head) 다시 고르기 - '끝' → 어긋난 시작 화살촉 지움(끝 원 · 크게는 남음) · '양쪽' → 시작은 옛 꼴(삼각 · 크게 polygon) · '없음' → 화살촉 모두 지움 · 덱 head none · 화면 옛 직선(<line> · path 없음)",
     r"""await goS(2); if(S.sel!=='L1'&&!await SEL('L1')) return J({sel:S.sel}); const st={};
for(const v of ['end','both','none']){ if(!await segv('head',v)) return 'no head seg '+v; const e=EL('L1'); st[v]={head:e.head,a:e.arrowStart||null,b:e.arrowEnd||null,g:lineGeo('L1')}; }
const O={type:'oval',size:'lg'};
const ok=st.end.head==='end'&&st.end.a===null&&J(st.end.b)===J(O)&&J(st.end.g)===J(X.lines['head:end'])&&st.both.head==='both'&&st.both.a===null&&J(st.both.b)===J(O)&&J(st.both.g)===J(X.lines['head:both'])
 &&st.none.head==='none'&&st.none.a===null&&st.none.b===null&&J(st.none.g)===J(X.lines['head:none']);
return ok||J(st);"""),
]
S4 = [
    ("④ 글머리 b1 속성 항목 'I.' · 하위 'i)' → 덱 marker 'I.' · subMarker 'i)' · 화면 기호 I. i) ii) II. III.(로마 · 하위는 상위마다 다시) · 글 시작 59 · 61 · 61 · 59 · 59px(1415120 - 수준마다 가장 넓은 번호 III. · ii) 폭 하나) / "
     "b2 글 앞 'I. II. III.'(marker 없음) = 자동 감지 로마 - 기호 칸 I. II. III. · 글 시작 59 · 59 · 59 · 화면에서 잰 글 x 셋이 같음 / b3 'I. J.' = 알파벳 - 기호 칸 I. J. · 33 · 33",
     r"""await goS(3); if(!await SEL('b1')) return J({sel:S.sel}); const a=await segv('marker','I.'), b=await segv('subMarker','i)'); if(!a||!b) return J({a,b});
await esc(); const e=EL('b1'); const m={}; for(const id of ['b1','b2','b3']) m[id]={glyphs:glyphs(id),pads:pads(id)};
const tx=(id)=>{const el=E(id), r0=el.getBoundingClientRect(), sc=r0.width/EL(id).w; return [...el.querySelectorAll('.rs-p')].map(p=>{const bu=p.querySelector('.rs-bu'), g=document.createRange(); g.selectNodeContents(p); if(bu) g.setStartAfter(bu); const rc=g.getClientRects()[0]; return rc?Math.round((rc.left-r0.left)/sc*100)/100:null;});};
const x2=tx('b2'), same2=x2.length===3&&x2.every(v=>v!=null&&Math.abs(v-x2[0])<0.6);
return (e.marker==='I.'&&e.subMarker==='i)'&&!('marker' in EL('b2'))&&!('marker' in EL('b3'))&&J(m)===J(X.bul)&&same2)||J({mk:e.marker,sm:e.subMarker,m,want:X.bul,x2});"""),
]
S5 = [
    ("⑤a 저장 뒤 서버 사본 요약(도형 5종 글 · L1 head none · 선 L2~L5 · D1~D9 · b1 marker) + PPTX 내보내기(POST /api/export → zip 풀기) - 1장 prstGeom cloud · heart · flowChartDecision · irregularSeal1 · ribbon2 / "
     "2장 bentConnector3 ×2 · curvedConnector3 ×2(세로 먼저 둘은 xfrm rot 5400000) · prstDash lgDashDot · sysDot(L3) · dash … · headEnd stealth sm/sm · tailEnd oval med/med · tailEnd triangle lg(옛 머리) · headEnd diamond lg · tailEnd arrow sm / "
     "3장 buAutoNum romanUcPeriod · romanLcParenR · alphaUcPeriod startAt 9 · 10 / 4장 '쪽 ' + a:fld type=\"slidenum\"(글 4) + ' 끝'",
     r"""await esc(); await until(()=>!S.dirty,10000); await w(600); const d0=await getDeck('__DECK__'); const s0=sumOf(d0);
const buf=await exportOf('__DECK__'); if(!buf) return 'export failed'; const f=xmlFacts(await unzip(buf));
return (J(s0)===J(X.src)&&J(f)===J(X.xml1))||J({src:deepDiff(s0,X.src,'',[]),xml:deepDiff(f,X.xml1,'',[])});"""),
    (f"⑤b 왕복 2회 - 내보낸 PPTX → {NAME_RT1} 가져오기(경고 없음) → 그 덱 내보내기(XML 사실 = 1회째와 같음) → {NAME_RT2} 가져오기(경고 없음) · "
     "rt1 요약 = 도형 이름 · 글 · 선 경로 · 화살촉 · 글머리 그대로(바뀌는 것 실측: sysDot → dot(같은 무늬) · 화살촉 있는 선 type arrow · 선 head none 적힘 · b2 marker I. · b3 marker A. start 9) · {page} 유지 · rt2 = rt1(id · src 빼고 전부)",
     r"""await esc(); await until(()=>!S.dirty,10000); await w(400);
const b1=await exportOf('__DECK__'); if(!b1) return 'export failed';
const r1=await importNoWarn(new File([b1],'""" + NAME_RT1 + r"""',{type:MIME}),'""" + NAME_RT1[:-5] + r"""'); if(r1.e) return r1.e; if(!r1.opened) return J({r1});
sessionStorage.setItem('s2_rt1',r1.id); await until(()=>!S.dirty,10000); await w(400);
const b2=await exportOf(r1.id); if(!b2) return 'export rt1 failed'; const f2=xmlFacts(await unzip(b2));
const r2=await importNoWarn(new File([b2],'""" + NAME_RT2 + r"""',{type:MIME}),'""" + NAME_RT2[:-5] + r"""'); if(r2.e) return r2.e; if(!r2.opened) return J({r2});
sessionStorage.setItem('s2_rt2',r2.id);
const d1=await getDeck(r1.id), d2=await getDeck(r2.id); const bad={};
if(r1.dl.open) bad.dlg1=r1.dl.warn; if(r2.dl.open) bad.dlg2=r2.dl.warn;
const x1=deepDiff(sumOf(d1),X.rt1,'',[]), x2=deepDiff(sumOf(d2),X.rt2,'',[]), x12=deepDiff(canon(d1),canon(d2),'',[]), xf=deepDiff(f2,X.xml2,'',[]);
if(x1.length) bad.rt1=x1; if(x2.length) bad.rt2=x2; if(x12.length) bad.same=x12; if(xf.length) bad.xml2=xf;
return !Object.keys(bad).length||J(bad);"""),
]

PG0 = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
const X=__X__;
const lab=(b)=>{const s=[...b.querySelectorAll('span')].filter(x=>!x.classList.contains('k')).map(x=>x.textContent.trim()).filter(Boolean); return s.length?s[s.length-1]:b.textContent.replace(/^✓\s*/,'').trim();};
const closeM=async()=>{if(q('.menu')){document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true,cancelable:true})); await w(200); qa('.menu').forEach(m=>m.remove());}};
"""
S6 = [
    ("⑥a 페이지(page.html) - NexaShape.kindList('page') = 사각형 · 둥근 사각형 · 타원 · 선 · 화살표 · 대괄호 [ ] · 중괄호 { }(9종 - 전과 같음) · 도구 '도형' 메뉴 = 글 상자 + 그 9종(무리 차례) · 슬라이드 도형 이름(구름 · 하트 …) 없음",
     "page", r"""await until(()=>window.NexaPageEditor&&NexaPageEditor.S&&NexaPageEditor.S.deck,20000); await w(500);
const kl=NexaShape.kindList('page'); const b=q('#tools button[data-act="shape"]'); if(!b) return 'no shape tool button'; await closeM(); b.click(); await until(()=>q('.menu button'),3000);
const L=qa('.menu button').map(lab); await closeM();
return (J(kl)===J(X.page)&&J(L)===J(X.pageMenu)&&!L.some(t=>X.presetNames.includes(t)))||J({kl,L});"""),
    ("⑥b 시트(sheet.html) - NexaShape.kindList('sheet') = 사각형 · 둥근 사각형 · 타원 · 선 · 화살표(5종 - 전과 같음) · 칸 오른쪽 클릭 › 넣기 묶음의 '도형 넣기 - …' 항목 = 그 5종 차례 · 슬라이드 도형 이름 없음",
     "sheet", r"""await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&q('#grid td'),15000); await w(500);
const kl=NexaShape.kindList('sheet'); await closeM(); const td=q('#grid td[data-r="2"][data-c="2"]')||q('#grid td'); const r=td.getBoundingClientRect(); const o={bubbles:true,cancelable:true,button:2,clientX:r.left+5,clientY:r.top+5};
td.dispatchEvent(new MouseEvent('mousedown',o)); td.dispatchEvent(new MouseEvent('contextmenu',o)); if(!await until(()=>q('.menu button'),3000)) return 'no grid menu';
const sb=qa('.menu button[data-sub]').find(b=>lab(b)==='넣기'); if(!sb){ const L0=qa('.menu button').map(lab); await closeM(); return J({noSub:L0}); }
sb.click(); await until(()=>qa('.menu button').some(b=>/^도형 넣기 - /.test(lab(b))),3000); const all=qa('.menu button').map(lab); const L=all.filter(t=>/^도형 넣기 - /.test(t)); await closeM();
return (J(kl)===J(X.sheet)&&J(L)===J(X.sheet.map(x=>'도형 넣기 - '+x[1]))&&!all.some(t=>X.presetNames.some(n=>t.endsWith(' - '+n))))||J({kl,L,all});"""),
]

CLEAN = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const J=(o)=>JSON.stringify(o); await w(300);
const del=async(id)=>(await (await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:J({action:'delete',id})})).json()).ok;
const ids=[sessionStorage.getItem('s2_rt2'),sessionStorage.getItem('s2_rt1'),'__DECK__','__PG__','__SH__'].filter(Boolean); const st=[];
for(const id of ids) st.push(await del(id));
['s2_rt1','s2_rt2','s2_new'].forEach(k=>sessionStorage.removeItem(k));
const l=await (await fetch('/api/decks',{cache:'no-store'})).json(); const arr=Array.isArray(l)?l:(l&&Array.isArray(l.decks)?l.decks:[]);
const left=arr.filter(d=>ids.includes(d.id)).map(d=>d.id+':'+d.title);
return (ids.length===5&&st.every(Boolean)&&!left.length&&arr.length>0)||('cleanup '+J({ids,st,left,n:arr.length}));"""


def setup_js():
    """덱 zshapes2(deck0) · 페이지 zshapes2pg(page_doc.new_page - 개체 없음) · 시트 zshapes2sh 를 PUT"""
    sys.path.insert(0, str(ROOT / "studio"))
    os.environ.setdefault("NEXA_SLIDE_WORKSPACE", str(ROOT / "example"))
    import page_doc
    pg = page_doc.new_page(PG, "도형 2 페이지")
    for k in ("updated", "version"):
        pg.pop(k, None)
    sh = {"title": "도형 2 시트", "kind": "sheet", "slides": [], "sheets": [{"id": "t01", "name": "도형", "cells": {"A1": "a", "B2": 1}}]}
    return ("const J=(o)=>JSON.stringify(o); const put=async(id,d)=>(await fetch('/api/deck/'+id,{method:'PUT',headers:{'Content-Type':'application/json'},body:J(d)})).status;\n"
            f"const a=await put('{DECK}',{json.dumps(deck0(), ensure_ascii=False)}), b=await put('{PG}',{json.dumps(pg, ensure_ascii=False)}), c=await put('{SH}',{json.dumps(sh, ensure_ascii=False)});\n"
            "['s2_rt1','s2_rt2','s2_new'].forEach(k=>sessionStorage.removeItem(k)); return (a===200&&b===200&&c===200)||J({a,b,c});")


def scenario():
    X = json.dumps(EXPECT, ensure_ascii=False)
    fill = lambda js: (js.replace("__X__", X).replace("__KEYS__", json.dumps(KEYS)).replace("__DECK__", DECK)  # noqa: E731
                       .replace("__PG__", PG).replace("__SH__", SH))
    sl = [{"name": n, "js": fill(H + IMP + js)} for n, js in S1 + s2() + S3 + S4 + S5]
    pages = [
        {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": f"덱 만들기 - {DECK}(1 빈 장 · 2 선 L1 + L2~L5 경로/화살촉 + D1~D9 선 모양 9종 · 3 글머리 b1~b3 · 4 '쪽 {{page}} 끝') · 페이지 {PG} · 시트 {SH}",
                                                                "js": setup_js()}]},
        {"url": f"/studio/#{DECK}/1", "wait": 3000, "steps": sl},
        {"url": f"/studio/page.html?deck={PG}", "wait": 3000, "steps": [{"name": n, "js": fill(PG0 + js)} for n, kind, js in S6 if kind == "page"]},
        {"url": f"/studio/sheet.html?deck={SH}", "wait": 3000, "steps": [{"name": n, "js": fill(PG0 + js)} for n, kind, js in S6 if kind == "sheet"]},
        {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": f"⑦ 정리 - 가져온 덱 둘 · {DECK} · {PG} · {SH} 지우기(POST /api/decks delete → 휴지통) · /api/decks 목록에 남지 않음", "js": fill(CLEAN)}]},
    ]
    return {"base": "http://127.0.0.1:5667", "timeout": 900, "ignoreErrors": "api/engine( |$)", "pages": pages}


def check():
    m = measure()
    if m["node"] is None:
        print("  node 없음 - 화면 기대값을 잴 수 없음")
        return 1
    got = expect_from(m)
    bad = [k for k in EXPECT if got.get(k) != EXPECT[k]] + [k for k in got if k not in EXPECT]
    for k in bad:
        print("  ✗", k, json.dumps(got.get(k), ensure_ascii=False)[:500])
    extra = {"rtWarn": m["warn"] != [[], []], "rt1!=rt2": not m["same12"]}
    for k, v in extra.items():
        if v:
            bad.append(k)
            print("  ✗", k, m["warn"])
    print("check: " + ("모두 같음 " + str(len(EXPECT) + len(extra)) + "항목" if not bad else "다름 " + str(bad)))
    return 0 if not bad else 1


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass
    if "--measure" in sys.argv:
        print(json.dumps(measure(), ensure_ascii=False, indent=1))
        return
    if "--emit-expect" in sys.argv:
        print(json.dumps(expect_from(measure()), ensure_ascii=False, separators=(",", ":")))
        return
    if "--check" in sys.argv:
        sys.exit(check())
    doc = scenario()
    OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("ok", OUT, "steps", sum(len(p["steps"]) for p in doc["pages"]))


if __name__ == "__main__":
    main()
