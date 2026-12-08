# -*- coding: utf-8 -*-
"""Word 가 만든 문서 가져오기(import_docx) - 우리 내보내기와의 왕복이 아니라 Word(COM)가 직접 저장한 .docx 를 옮겨 본다.
    python studio/tests/page_word_import_test.py [--strict]
- docx_make_word.ps1 이 만든 문서(제목 1·2 · 굵게·빨강·형광 · 글머리·번호 2단계 · 가로·세로 병합 표 · 그림 · 쪽 나누기 · 머리말 + 쪽 번호 · 각주 · 글 상자)를
  import_docx.read 로 읽어 블록 종류·스타일·목록·표 병합·그림 수·머리말·경고를 기대와 대조한다. 틀리면 그 부분의 원본 XML 조각을 같이 찍는다.
- Word 가 없거나 사용자가 Word 를 띄워 두었으면 판정 불가 - SKIP 줄을 남기고 0(--strict 면 99)."""
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO))
os.environ.setdefault("NEXA_SLIDE_WORKSPACE", str(STUDIO.parent / "example"))
import tmpfiles  # noqa: E402
import officeutil  # noqa: E402 - Office 를 띄워도 되는가(DR-P26)
import testlock  # noqa: E402,F401 - Word 를 띄우는 시험은 한 번에 하나
import import_docx  # noqa: E402

for _s in (sys.stdout, sys.stderr): _s.reconfigure(encoding="utf-8", errors="replace")
FAILS = []


def check(name, cond, extra=""):
    print(("OK  " if cond else "FAIL"), name, "" if cond else str(extra)[:900])
    if not cond:
        FAILS.append(name)


def text(runs):
    return "".join(r.get("t", "") for r in runs or [])


def xml_around(doc_xml, needle, n=500):
    i = doc_xml.find(needle)
    return doc_xml[max(0, i - 200):i + n] if i >= 0 else f"(원본에 '{needle}' 없음)"


def main():
    if not officeutil.office_ok():
        officeutil.skip("Word 가 만든 문서 가져오기 시험 전체"); return 0
    pw = shutil.which("pwsh") or shutil.which("powershell")
    if os.name != "nt" or not pw:
        print("SKIP 판정 불가 - Windows·PowerShell 이 아님"); return 99
    with tmpfiles.temp_dir("nx-wimp-") as d:
        f = Path(d) / "word_made.docx"
        r = subprocess.run([pw, "-NoProfile", "-File", str(HERE / "docx_make_word.ps1"), "-Out", str(f)], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
        if r.returncode == 99:
            print("SKIP 판정 불가 -", r.stdout.strip()[-120:]); return 99
        check("Word 가 시험 문서를 만들었다(.docx)", r.returncode == 0 and f.is_file(), (r.returncode, (r.stdout + r.stderr)[-300:]))
        if not f.is_file():
            return 1
        data = f.read_bytes()
        with zipfile.ZipFile(f) as z:  # 닫아야 임시 폴더를 지운다
            dx = z.read("word/document.xml").decode("utf-8")
            hdrs = {n: z.read(n).decode("utf-8") for n in z.namelist() if re.match(r"word/header\d+\.xml", n)}
    doc, images, warns = import_docx.read(data, doc_id="wimp")
    bl = doc["blocks"]
    kinds = [b["type"] for b in bl]
    paras = [b for b in bl if b["type"] == "p"]
    rows = []

    def row(what, want, got, ok, xml=""):
        rows.append((what, want, got, "OK" if ok else "FAIL"))
        check(f"{what} - 기대 {want}", ok, f"실제 {got}" + (f"\n    원본 XML: {xml[:600]}" if xml and not ok else ""))

    h1 = next((b for b in paras if text(b.get("runs")) == "제목 하나"), {})
    h2 = next((b for b in paras if text(b.get("runs")) == "제목 둘"), {})
    row("제목 1 스타일", "h1", h1.get("style"), h1.get("style") == "h1", xml_around(dx, "제목 하나"))
    row("제목 2 스타일", "h2", h2.get("style"), h2.get("style") == "h2", xml_around(dx, "제목 둘"))
    fmt = next((b for b in paras if "굵게" in text(b.get("runs"))), {})
    runs = fmt.get("runs") or []
    bold = any(x.get("b") and "굵게" in x.get("t", "") for x in runs)
    red = any(str(x.get("c", "")).lower() in ("#ff0000", "ff0000") and "빨강" in x.get("t", "") for x in runs)
    hl = any(x.get("hl") and "형광" in x.get("t", "") for x in runs)
    row("글자 서식(굵게·빨강·형광)", "b · c #FF0000 · hl", json.dumps(runs, ensure_ascii=False)[:200], bold and red and hl, xml_around(dx, "굵게"))
    lst = [(text(b.get("runs")), (b.get("list") or {}).get("kind"), (b.get("list") or {}).get("level")) for b in paras if b.get("list")]
    # 단계는 원본 XML 의 ilvl 과 같아야 한다(이 PC 의 Word 자동화는 기본 글머리·번호에서 2단계를 만들지 못하고 ilvl 0 + 들여쓰기로 저장한다 - 그래서 기대를 원본에서 읽는다)
    src_lv = {}
    for m in re.finditer(r'<w:p\b(?:(?!</w:p>).)*?<w:ilvl w:val="(\d+)"/>(?:(?!</w:p>).)*?<w:t>([^<]*)</w:t>', dx):
        src_lv.setdefault(m.group(2), int(m.group(1)))
    want = [("글머리 하나", "bullet", src_lv.get("글머리 하나")), ("글머리 둘째 단계", "bullet", src_lv.get("글머리 둘째 단계")),
            ("번호 하나", "number", src_lv.get("번호 하나")), ("번호 둘째 단계", "number", src_lv.get("번호 둘째 단계"))]
    row("목록 kind · level(= 원본 ilvl)", want, lst, lst == want, xml_around(dx, "글머리 하나", 900))
    if all(w_[2] == 0 for w_ in want):
        print("  참고: Word 원본의 목록이 모두 ilvl 0 이다 - 2단계 목록 옮기기는 이 문서로는 확인하지 못함(미확인)")
    tb = next((b for b in bl if b["type"] == "table"), {})
    tr = tb.get("rows") or []
    spans = [[(c.get("colspan", 1), c.get("rowspan", 1)) for c in r_.get("cells") or []] for r_ in tr]
    ok_t = len(tr) == 3 and spans and spans[0][0][0] == 2 and len(spans[0]) == 2 and any(c[1] == 2 for c in spans[1]) and len(spans[2]) == 2
    row("표 3×3 · 가로 병합(1행 colspan 2) · 세로 병합(2행 rowspan 2, 3행 칸 2개)", "colspan 2 · rowspan 2", spans, ok_t, xml_around(dx, "칸11", 1200))
    t2 = next((b for b in bl if b["type"] == "table" and "너비11" in json.dumps(b, ensure_ascii=False)), {})
    r2 = t2.get("rows") or [{}, {}]
    hs = [r_.get("h") for r_ in r2]
    va = [[c.get("valign") for c in r_.get("cells") or []] for r_ in r2]
    # 칸 세로 맞춤의 기대는 원본 XML 의 vAlign 에서 읽는다(이 PC 의 Word 자동화는 Cell(2,2) 하나만 바꿔도 표의 모든 칸에 vAlign center 를 적는다 - 2026-11-29 확인)
    i2 = dx.find("너비11"); t0 = dx.rfind("<w:tbl>", 0, i2); t1 = dx.find("</w:tbl>", i2)
    src_va = [{"center": "middle", "bottom": "bottom"}.get((re.search(r'<w:vAlign w:val="(\w+)"', tc) or [None, None])[1]) for tc in re.findall(r"<w:tc>.*?</w:tc>", dx[t0:t1], re.S)] if t0 >= 0 else []
    want_va = [src_va[:2], src_va[2:4]]
    ok_w = t2.get("width") == 60 and t2.get("align") == "center" and len(hs) == 2 and hs[0] is not None and abs(hs[0] - 12) <= 0.3 and hs[1] is not None and abs(hs[1] - 7.1) <= 0.3 and va == want_va and src_va[3] == "middle"
    row("둘째 표(5c4f9b2) - 너비 60% · 가운데 · 1행 최소 높이 ≈12mm · 2행 정확한 높이 ≈7.1mm(최소로 읽음) · 칸 세로 맞춤 = 원본 vAlign((2,2) 가운데)", f"width 60 · center · h [12, 7.1] · valign {want_va}",
        json.dumps({"width": t2.get("width"), "align": t2.get("align"), "h": hs, "valign": va}, ensure_ascii=False), ok_w, xml_around(dx, "너비11", 900))
    # 칸 테두리(PG-123) - Word 가 (1,1) 아래를 1.5pt(sz 12)로 적은 것이 thick 으로 들어온다 · 보통 굵기(sz 4 - Word 가 이웃 칸에 같이 적는 변)는 옮기지 않는다. nil(선 없음)은 Word 자동화가 적지 않아 여기서는 못 본다(docx_make_word.ps1 주석)
    cb = [[c.get("border") or {} for c in r_.get("cells") or []] for r_ in r2]
    ok_b = len(cb) == 2 and len(cb[0]) == 2 and cb[0][0] == {"bottom": "thick"} and cb[0][1] == {}
    row("둘째 표 칸 테두리(PG-123) - (1,1) bottom thick · (1,2) 없음", "{bottom: thick} · {}", json.dumps(cb, ensure_ascii=False), ok_b, xml_around(dx, "너비11", 900))
    nimg = sum(1 for b in bl if b["type"] == "image")
    row("그림 수 - 그림만 있는 문단의 그림 블록 1 · 꺼낸 파일 = 1 + 글 사이 그림 조각 1 + 떠 있는 그림 2 + 옆 흐름 그림 2", 1, f"{nimg} (꺼낸 파일 {len(images)})", nimg == 1 and len(images) == 6, xml_around(dx, "<w:drawing", 300))
    row("쪽 나누기", "break 1", kinds.count("break"), kinds.count("break") >= 1, xml_around(dx, 'w:type="page"', 200))
    hd = text(((doc.get("page") or {}).get("header") or {}).get("blocks", [{}])[0].get("runs") if ((doc.get("page") or {}).get("header") or {}).get("blocks") else [])
    num = (doc.get("page") or {}).get("number") or {}
    row("머리말 글", "머리말 글", hd, "머리말 글" in hd, next(iter(hdrs.values()), "")[:600])
    row("쪽 번호(머리말 필드)", "number.show 또는 경고", json.dumps(num, ensure_ascii=False), bool(num.get("show")) or any("쪽 번호" in w for w in warns), next(iter(hdrs.values()), "")[:600])
    wtxt = " | ".join(warns)
    # b3d6d8e 부터 떠 있는 글 상자(기본 도형)는 개체로 들어온다 - 본문 문단에는 없고, 개체 하나(사각형 · 안의 글 · 자리·크기 > 0 · 매인 문단이 본문에 있음)
    objs = [o for o in doc.get("objects") or [] if o.get("type") != "image"]  # 그림 개체(d1dc664)는 아래에서 따로 본다
    tbx = [o for o in objs if "글 상자 글" in " ".join(text(b.get("runs")) for b in (o.get("blocks") or []))]
    inbody = [text(b.get("runs")) for b in paras if "글 상자 글" in text(b.get("runs"))]
    ids = {b.get("id") for b in bl}
    o0 = tbx[0] if tbx else {}
    row("글 상자 - 개체 1개 + 둥근 사각형 1개(안의 글 '글 상자 글' · 자리·크기 > 0 · 매인 문단 있음) · 본문 문단에는 없음", "개체 1 · 본문 0",
        json.dumps({"objs": len(objs), "tbx": [{k: o.get(k) for k in ("shape", "x", "y", "w", "h", "anchor", "rel")} for o in tbx], "inbody": len(inbody)}, ensure_ascii=False),
        len(tbx) == 1 and len(objs) == 2 and not inbody and o0.get("w", 0) > 0 and o0.get("h", 0) > 0 and (o0.get("x", 0) > 0 or o0.get("y", 0) > 0) and o0.get("anchor") in ids, xml_around(dx, "상자 글", 300))
    rr = [o for o in objs if o not in tbx]
    r0 = rr[0] if rr else {}
    row("도형 - Word 에서 그림자 · 모서리 조정값(0.25)을 준 둥근 사각형 → 개체(round · radius = 짧은 변 × 0.25 · shadow true · e7081d5)", "round · radius · shadow",
        json.dumps({k: r0.get(k) for k in ("shape", "w", "h", "radius", "shadow", "rot")}, ensure_ascii=False),
        len(rr) == 1 and r0.get("shape") == "round" and r0.get("shadow") is True and abs((r0.get("radius") or 0) - min(r0.get("w", 0), r0.get("h", 0)) * 0.25) < 0.3, xml_around(dx, "roundRect", 400))
    # 떠 있는 그림(d1dc664) - Word 가 만든 글 뒤 · 위아래 그림 → 그림 개체(문단 기준 · 자리·크기 · z behind / wrap topbottom · 매인 문단)
    pid = {b.get("id"): text(b.get("runs")) for b in paras}
    gi = [o for o in doc.get("objects") or [] if o.get("type") == "image"]
    near = lambda a_, b_: a_ is not None and abs(a_ - b_) <= 0.5  # noqa: E731
    gb = next((o for o in gi if pid.get(o.get("anchor")) == "떠 있는 그림 문단"), {})
    gt = next((o for o in gi if pid.get(o.get("anchor")) == "위아래 그림 문단"), {})
    ok_g = (len([o for o in gi if o.get("wrap") != "square"]) == 2 and gb.get("rel") == "para" and gb.get("z") == "behind" and not gb.get("wrap") and near(gb.get("w"), 31.8) and near(gb.get("h"), 15.9) and near(gb.get("x"), 21.2) and near(gb.get("y"), 2.1)
            and gt.get("rel") == "para" and gt.get("wrap") == "topbottom" and not gt.get("z") and near(gt.get("w"), 28.2) and near(gt.get("h"), 14.1) and all(o.get("src") in images for o in gi))
    row("떠 있는 그림 2개 - 글 뒤(문단 기준 21.2·2.1mm · 31.8×15.9) · 위아래(wrap topbottom · 28.2×14.1) · 매인 문단 · 파일 꺼냄", "그림 개체 2",
        json.dumps([{k: o.get(k) for k in ("rel", "x", "y", "w", "h", "z", "wrap")} | {"anchor": pid.get(o.get("anchor"))} for o in gi], ensure_ascii=False), ok_g, xml_around(dx, "떠 있는 그림 문단", 1500))
    # 옆으로 흐름(2cf1c00) - Word 가 만든 정사각형 둘러싸기(왼쪽 맞춤 · 오른쪽 맞춤) → wrap square · side(오른쪽만) · rel para · x 0 · 크기(60×40pt = 21.2×14.1mm · 50×30pt = 17.6×10.6mm)
    sl = next((o for o in gi if pid.get(o.get("anchor"), "").startswith("옆 흐름 왼쪽")), {})
    sr = next((o for o in gi if pid.get(o.get("anchor"), "").startswith("옆 흐름 오른쪽")), {})
    ok_s = (sl.get("wrap") == "square" and not sl.get("side") and sl.get("rel") == "para" and sl.get("x") == 0 and near(sl.get("w"), 21.2) and near(sl.get("h"), 14.1)
            and sr.get("wrap") == "square" and sr.get("side") == "right" and sr.get("rel") == "para" and sr.get("x") == 0 and near(sr.get("w"), 17.6) and near(sr.get("h"), 10.6) and not sl.get("z") and not sr.get("z"))
    row("옆으로 흐름 그림 2개(Word 정사각형 둘러싸기) - 왼쪽 맞춤 → square · side 없음 21.2×14.1 / 오른쪽 맞춤 → square · side right 17.6×10.6 · 문단 기준 · x 0", "square 2",
        json.dumps([{k: o.get(k) for k in ("rel", "x", "y", "w", "h", "z", "wrap", "side")} for o in (sl, sr)], ensure_ascii=False), ok_s, xml_around(dx, "옆 흐름 왼쪽", 1500))
    # 글자처럼(PG-126) - Word 가 한 문단 안 글 사이에 넣은 inline 그림 → 문단이 쪼개지지 않고 그림 조각 {t: U+FFFC, img: {src, w}} · 앞뒤 글 그대로
    ip = next((b for b in paras if "글 사이" in "".join(r.get("t", "") for r in (b.get("runs") or []) if not r.get("img"))), {})
    irs = [r for r in (ip.get("runs") or []) if r.get("img")]
    itx = "".join(("□" if r.get("img") else r.get("t", "")) for r in (ip.get("runs") or []))
    ok_i = len(irs) == 1 and len(irs[0].get("t", "")) == 1 and irs[0]["img"].get("src") in images and (irs[0]["img"].get("w") or 0) > 0 and itx == "글 사이 □ 그림 뒤 글"
    row("글 사이 inline 그림(PG-126) - 한 문단 · 그림 조각 1(길이 1 · 꺼낸 파일 · 너비) · 앞뒤 글 그대로", "글 사이 □ 그림 뒤 글", itx, ok_i, xml_around(dx, "글 사이", 900))
    # 미주(PG-105) - Word 가 만든 미주 2개 → 글 조각 en(문서 순서) · 문서 끝 묶음 블록 하나 · '미주는 옮기지 않았다' 경고 없음
    ens = [r.get("en") for b in paras for r in (b.get("runs") or []) if r.get("en")]
    enb = [b for b in bl if b.get("type") == "endnotes"]
    row("미주 2개 - 글 조각 en '첫 미주 글' · '둘째 미주 글'(차례) · 끝 묶음 블록 1 · 경고 없음", "en 2 · 묶음 1", json.dumps({"en": ens, "blocks": len(enb), "last": bl[-1].get("type") if bl else None}, ensure_ascii=False),
        ens == ["첫 미주 글", "둘째 미주 글"] and len(enb) == 1 and bl[-1].get("type") == "endnotes" and not any("미주" in w for w in warns), xml_around(dx, "endnoteReference", 400))
    # 너비가 다른 단(PG-101) - Word 가 문서 끝에 더한 2단 구역(첫 단 = 둘째의 2배 · 같은 간격 아님) → 마지막 구역이라 page.columns {count 2 · widths ≈ [2, 1]} · 앞 구역은 구역 나누기. 이 구역은 머리말을 앞에서 잇는다(아래 '머리말 글' · '쪽 번호' 가 ece03ac 의 거슬러 찾기를 본다)
    cws = [c for c in [((doc.get("page") or {}).get("columns"))] + [b.get("columns") for b in bl if b.get("type") == "break" and b.get("kind") == "section"] if isinstance(c, dict)]
    c2 = next((c for c in cws if c.get("count") == 2 and c.get("widths")), {})
    ok_c = bool(c2) and len(c2["widths"]) == 2 and abs(c2["widths"][0] / c2["widths"][1] - 2) < 0.05
    row("너비가 다른 2단(PG-101) - columns.widths ≈ [2, 1]", "count 2 · widths 2:1", json.dumps(cws, ensure_ascii=False), ok_c, xml_around(dx, "w:cols", 400))
    fns = [r.get("fn") for b in paras for r in (b.get("runs") or []) if r.get("fn")]  # 12196f5 부터 각주는 경고가 아니라 글 조각 fn 으로 들어온다
    row("각주 - 글 조각 fn '각주 글' 1개(경고 아님)", "fn 1개", fns, len(fns) == 1 and "각주 글" in fns[0] and not re.search("각주", wtxt), xml_around(dx, "footnoteReference", 300))
    row("경고 - 글 상자·떠 있는 개체 경고 없음(개체로 옮겨짐)", "경고 없음", wtxt[:200], not re.search("글 상자|떠 있는|도형|개체", wtxt))
    row("문단 글 보존(각주 붙는 문단·둘째 쪽)", "둘 다", [text(b.get("runs")) for b in paras if "각주" in text(b.get("runs")) or "둘째 쪽" in text(b.get("runs"))],
        any("각주가 붙는 문단" in text(b.get("runs")) for b in paras) and any("둘째 쪽 문단" == text(b.get("runs")) for b in paras))
    print("\n블록 종류:", " ".join(kinds))
    print("경고:", wtxt or "(없음)")
    print("\n| 항목 | 기대 | 실제 | 결과 |\n|---|---|---|---|")
    for w_, a, g, o in rows:
        print(f"| {w_} | {str(a)[:60]} | {str(g)[:90]} | {o} |")
    print(f"\n{'전부 통과' if not FAILS else '실패: ' + ', '.join(FAILS)}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    rc = main()
    sys.exit(rc if rc != 99 or "--strict" in sys.argv else 0)
