# -*- coding: utf-8 -*-
"""시트 도형 XLSX 회전 앵커(PG-129) - 45°~134° · 225°~314° 로 돌린 도형도 칸 앵커(twoCellAnchor)로 내보내 행 · 열을 넣거나 지우면 칸과 같이 움직이게.
엑셀은 그 각도에서 앵커를 "돌린 뒤 상자"(가로 · 세로를 맞바꾼 상자 · 가운데 그대로)로 읽는다(1d3e847 - 그때는 absoluteAnchor 로 풀었다).
보는 것: 각도별 앵커 종류 · from/to 칸과 오프셋(열 너비 · 행 높이 · 숨긴 열로 직접 셈) · xfrm ext 는 돌리기 전 그대로 · 그 밖의 앵커(회전 없음 · 30° · 그림 · 선)는
_rot_cells 를 끈 출력(= 예전 출력)과 글자 그대로 같음 · 칸을 셈하지 못하면 예전처럼 absoluteAnchor.
내보내기만 한다(가져오기 sheet_import 는 Excel 을 띄울 수 있어 부르지 않는다) - 서버 · Office 없음.
  python xlsx_rot_anchor_test.py"""
import os
import re
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import tmpfiles  # noqa: E402
TMP = tmpfiles.process_dir("xlsx-rot")  # 시험이 끝나면 지운다
(TMP / "nexa-slide.json").write_text("{}", encoding="utf-8")
os.environ["NEXA_SLIDE_WORKSPACE"] = str(TMP)  # export_xlsx 가 common 을 읽는다 - 빈 작업 공간이면 된다
import export_xlsx  # noqa: E402

FAILS = []


def check(name, ok, got=None):
    print(("OK   " if ok else "FAIL ") + name + ("" if ok else f" → {got}"))
    if not ok:
        FAILS.append(name)


COLW, ROWH, NROW = 100, 20, 120  # 열 A~J 100px · 행 1~120 20px(기본값에 기대지 않게 모두 정한다)
EMU = lambda px: int(0.5 + 9525 * px)  # noqa: E731 - XlsxWriter 와 같은 반올림


def cell(px, sizes):
    """시트 왼쪽(위)에서 px → (칸 번호, 칸 안 px) - XlsxWriter 처럼 크기 0(숨김) 칸은 건너뛴다"""
    k = 0
    while px >= sizes(k):
        px -= sizes(k)
        k += 1
    return k, px


def expect(at_col, at_row, dx, dy, w, h, rot, hidden=()):
    """그 도형의 from/to(EMU) - 45~134° · 225~314° 는 가운데가 같은 세로×가로 상자(음수면 0)"""
    cs = lambda k: 0 if k in hidden else COLW  # noqa: E731
    rs = lambda k: ROWH  # noqa: E731
    x = sum(cs(k) for k in range(at_col)) + dx
    y = at_row * ROWH + dy
    a = rot % 360
    if 45 <= a < 135 or 225 <= a < 315:
        x, y, w, h = max(0, x + (w - h) / 2), max(0, y + (h - w) / 2), h, w
    (c1, x1), (r1, y1) = cell(x, cs), cell(y, rs)
    (c2, x2), (r2, y2) = cell(x1 + w, lambda k: cs(c1 + k)), cell(y1 + h, lambda k: rs(r1 + k))
    return (c1, EMU(x1), r1, EMU(y1), c1 + c2, EMU(x2), r1 + r2, EMU(y2))


def anchors(path):
    with zipfile.ZipFile(path) as z:
        x = z.read("xl/drawings/drawing1.xml").decode("utf-8")
    return re.findall(r"(<xdr:(twoCellAnchor|absoluteAnchor)[^>]*>.*?</xdr:\2>)", x, re.S)


def fromto(block):
    g = re.search(r"<xdr:from><xdr:col>(\d+)</xdr:col><xdr:colOff>(\d+)</xdr:colOff><xdr:row>(\d+)</xdr:row><xdr:rowOff>(\d+)</xdr:rowOff></xdr:from>"
                  r"<xdr:to><xdr:col>(\d+)</xdr:col><xdr:colOff>(\d+)</xdr:colOff><xdr:row>(\d+)</xdr:row><xdr:rowOff>(\d+)</xdr:rowOff></xdr:to>", block)
    return tuple(int(v) for v in g.groups()) if g else None


def main():
    from PIL import Image
    (TMP / "assets" / "images").mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (40, 20), (200, 85, 61)).save(TMP / "assets" / "images" / "p.png")
    angs = [0, 30, 60, 90, 120, 240, 300]
    dr = [{"type": "shape", "id": f"r{a}", "shape": "rect", "at": f"C{6 + i * 12}", "dx": 10, "dy": 5, "w": 160, "h": 40, "rot": a} for i, a in enumerate(angs)]
    dr.insert(2, {"type": "image", "id": "im", "src": "assets/images/p.png", "at": "H3", "w": 40, "h": 20})
    dr += [{"type": "shape", "id": "ln", "shape": "line", "at": "H10", "w": 80, "h": 30},
           {"type": "shape", "id": "ar", "shape": "arrow", "at": "H20", "w": 60, "h": 0, "rot": 90},  # 선은 회전을 쓰지 않는다 - 앵커 그대로
           {"type": "shape", "id": "el", "shape": "ellipse", "at": "H30", "w": 80, "h": 50, "rot": 0},
           {"type": "shape", "id": "edge", "shape": "rect", "at": "A1", "w": 200, "h": 20, "rot": 90},  # 시트 위로 넘친다 → 0 으로(예전과 같다)
           {"type": "shape", "id": "hid", "shape": "round", "at": "B100", "dx": 30, "w": 120, "h": 40, "rot": 270}]  # 돌린 상자가 숨긴 열 C 를 건너뛴다
    sheet = {"id": "t1", "name": "R", "cells": {"A1": 1}, "cols": {chr(65 + k): COLW for k in range(10)}, "rows": {str(r): ROWH for r in range(1, NROW + 1)}, "drawings": dr}
    hid = {**sheet, "hiddenCols": ["C"]}
    deck = {"id": "rq", "title": "회전", "kind": "sheet", "sheets": [hid]}
    export_xlsx.export(deck, TMP / "new.xlsx")
    orig = export_xlsx._rot_cells
    export_xlsx._rot_cells = lambda *a, **k: None  # 칸을 셈하지 않는 길 = 예전 출력(절대 자리 앵커)
    try:
        export_xlsx.export(deck, TMP / "old.xlsx")
    finally:
        export_xlsx._rot_cells = orig
    new, old = anchors(TMP / "new.xlsx"), anchors(TMP / "old.xlsx")
    sp = [(b, k) for b, k in new if re.search(r"<xdr:sp[ >]", b)]
    rot_in = lambda a: 45 <= a % 360 < 135 or 225 <= a % 360 < 315  # noqa: E731

    # ① 각도별 앵커 종류 - 모두 twoCellAnchor · 여는 태그(editAs)는 각도와 무관하게 같다
    kinds = [k for _, k in sp]
    opens = {re.match(r"<xdr:twoCellAnchor[^>]*>", b).group(0) for b, k in sp if k == "twoCellAnchor"}
    check("① 0 · 30 · 60 · 90 · 120 · 240 · 300° + 타원 · 가장자리 · 숨긴 열 - 도형 앵커가 모두 twoCellAnchor · 여는 태그 하나(editAs 같음)",
          kinds == ["twoCellAnchor"] * (len(angs) + 3) and len(opens) == 1, (kinds, opens))

    # ② from/to 칸 · 오프셋 - 45~134° · 225~314° 는 가운데가 같은 세로×가로 상자, 그 밖은 돌리기 전 상자
    got = [fromto(b) for b, _ in sp[:len(angs)]]
    want = [expect(2, 5 + i * 12, 10, 5, 160, 40, a, hidden={2}) for i, a in enumerate(angs)]
    check("② 각도별 from/to(열 · 열 오프셋 · 행 · 행 오프셋 EMU) = 직접 셈(숨긴 열 C 포함)",
          got == [(w[0], w[1], w[2], w[3], w[4], w[5], w[6], w[7]) for w in want], {"got": got, "want": want})
    edge, hb = fromto(sp[len(angs) + 1][0]), fromto(sp[len(angs) + 2][0])
    check("② 가장자리(A1 · 200×20 · 90°) - 위로 넘친 것은 0 으로 · 숨긴 열(270°) - 돌린 상자 칸 셈이 숨긴 열 C 를 건너뜀",
          edge == expect(0, 0, 0, 0, 200, 20, 90, hidden={2}) and hb == expect(1, 99, 30, 0, 120, 40, 270, hidden={2}), {"edge": edge, "hid": hb})

    # ③ ext - xfrm 은 모든 각도에서 돌리기 전 160×40 · 앵커 상자 크기(from~to)는 돌린 각도면 40×160
    xf = [re.search(r'<a:ext cx="(\d+)" cy="(\d+)"/>', b).groups() for b, _ in sp[:len(angs)]]

    def box(t, hidden=(2,)):  # from/to → 상자 가로 · 세로 px
        cs = lambda k: 0 if k in hidden else COLW  # noqa: E731
        x1 = sum(cs(k) for k in range(t[0])) + t[1] / 9525
        x2 = sum(cs(k) for k in range(t[4])) + t[5] / 9525
        return round(x2 - x1), round((t[6] * ROWH + t[7] / 9525) - (t[2] * ROWH + t[3] / 9525))
    sizes = [box(t) for t in got]
    check("③ xfrm ext 는 돌리기 전(1524000×381000) · 앵커 상자는 45~134° · 225~314° 만 가로 · 세로 맞바꿈(40×160)",
          all(x == ("1524000", "381000") for x in xf) and sizes == [(40, 160) if rot_in(a) else (160, 40) for a in angs], {"xfrm": xf, "box": sizes})

    # ④ 그 밖의 앵커(회전 없음 · 30° · 그림 · 선 · 화살표 · 타원)는 예전 출력과 글자 그대로
    keep = [i for i, (b, _) in enumerate(new) if not (re.search(r"<xdr:sp[ >]", b) and re.search(r'<a:xfrm rot="(\d+)"', b) and rot_in(int(re.search(r'<a:xfrm rot="(\d+)"', b).group(1)) / 60000))]
    check("④ 회전 범위 밖 도형 · 그림 · 선 · 화살표(90° 여도 선) · 타원의 앵커 XML = 예전 출력과 같다(글자 그대로) · 앵커 수 같음",
          len(new) == len(old) and len(keep) == len(new) - 7 and all(new[i] == old[i] for i in keep), {"n": (len(new), len(old)), "keep": len(keep)})
    # 예전 길: 칸을 셈하지 못하면 absoluteAnchor(가로 · 세로 바꾼 ext · 가운데 그대로)
    oldk = [k for b, k in old if re.search(r"<xdr:sp[ >]", b)]
    check("⑤ 칸을 셈하지 못하면(_rot_cells None) 예전처럼 그 각도만 absoluteAnchor",
          oldk == ["absoluteAnchor" if rot_in(a) else "twoCellAnchor" for a in angs] + ["twoCellAnchor", "absoluteAnchor", "absoluteAnchor"], oldk)
    # 돌린 도형의 내용(xfrm · 모양 · 글)은 앵커만 빼고 예전과 같다
    body = lambda b: re.sub(r"^<xdr:(twoCellAnchor|absoluteAnchor)[^>]*>(<xdr:from>.*?</xdr:to>|<xdr:pos[^>]*/><xdr:ext[^>]*/>)", "", b, flags=re.S).rsplit("</xdr:", 1)[0]  # noqa: E731
    check("⑥ 돌린 도형의 앵커 안쪽(xdr:sp · clientData)은 예전과 같다",
          all(body(new[i][0]) == body(old[i][0]) for i in range(len(new)) if i not in keep), [i for i in range(len(new)) if i not in keep])
    # ⑦ 그림(0.26.59) - 돌린 그림(xdr:pic)도 도형과 같은 앵커 규칙 · xfrm 에 rot · ext 는 돌리기 전
    pd = [{"type": "image", "id": f"g{a}", "src": "assets/images/p.png", "at": f"C{6 + i * 12}", "dx": 10, "dy": 5, "w": 160, "h": 40, **({"rot": a} if a else {})} for i, a in enumerate(angs)]
    export_xlsx.export({"id": "pq", "title": "그림 회전", "kind": "sheet", "sheets": [{**sheet, "drawings": pd}]}, TMP / "pic.xlsx")
    pa = [(b, k) for b, k in anchors(TMP / "pic.xlsx") if "<xdr:pic>" in b]
    pgot = [fromto(b) for b, _ in pa]
    pwant = [expect(2, 5 + i * 12, 10, 5, 160, 40, a) for i, a in enumerate(angs)]
    prot = [(re.search(r'<a:xfrm(?: rot="(\d+)")?>', b) or [None, "?"])[1] for b, _ in pa]
    pext = [re.search(r'<a:ext cx="(\d+)" cy="(\d+)"/>', b).groups() for b, _ in pa]
    check("⑦ 그림 0 · 30 · 60 · 90 · 120 · 240 · 300° - 앵커 모두 twoCellAnchor · from/to = 도형과 같은 셈(45~134° · 225~314° 는 돌린 뒤 상자) · xfrm rot = 도 × 60000 · ext 는 돌리기 전",
          [k for _, k in pa] == ["twoCellAnchor"] * len(angs) and pgot == pwant and prot == [str(a * 60000) if a else None for a in angs] and all(e == ("1524000", "381000") for e in pext),
          {"got": pgot, "want": pwant, "rot": prot, "ext": pext})
    print("\n실패:", FAILS or "없음")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
