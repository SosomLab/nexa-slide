#!/usr/bin/env python3
"""DOCX 내보내기 그림 중복 제거(0.26.74) - export_docx.Ctx.media_rel: 바이트가 같은 그림(같은 확장자)은 media 파트 하나 · 관계 id 하나를 같이 쓴다.
보는 것: 겹치는 그림이 없는 문서 = 전처럼 그림마다 image<n> · 관계 차례 · 이름 그대로 · 같은 src 를 블록 · 떠 있는 개체 · 줄 안 그림으로 세 번 = media 하나 · r:embed 하나 ·
  그림 관계 하나 · docPr id 는 그대로 셋(1 · 2 · 3) · src 가 달라도 바이트가 같으면 하나 · 바이트가 같아도 확장자가 다르면 따로 · [Content_Types] 확장자 · 문서 형식.
export_docx.build(메모리 - 파일 · 임시 폴더 · Word 없음).
실행: python studio/tests/docx_media_dedup_test.py
"""
import io
import re
import struct
import sys
import zipfile
import zlib
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDIO))
for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")
import export_docx as X  # noqa: E402
import page_doc as P  # noqa: E402

FAILS, N = [], [0]


def check(name, ok, got=None):
    N[0] += 1
    print(("OK   " if ok else "FAIL ") + name + ("" if ok else f" → {got!r}"[:500]))
    if not ok:
        FAILS.append(name)


def png(w, h, rgb=b"\xcc\x55\x3d"):
    raw = b"".join(b"\x00" + rgb * w for _ in range(h))
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)  # noqa: E731
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


A, B = png(4, 2), png(4, 2, b"\x10\x20\x30")


def doc_of(srcs):
    """srcs = [블록 그림 src, 떠 있는 그림 src, 줄 안 그림 src]"""
    d = P.new_page("dd", "그림 겹침")
    d["blocks"] = [{"id": "p1", "type": "p", "runs": [{"t": "앞 "}, {"t": P.OBJ, "img": {"src": srcs[2], "w": 20, "h": 10}}, {"t": " 뒤"}]},
                   {"id": "im1", "type": "image", "src": srcs[0], "w": 60}]
    d["objects"] = [{"id": "g1", "type": "image", "src": srcs[1], "anchor": "p1", "rel": "page", "x": 30, "y": 40, "w": 50, "h": 25}]
    return d


def parts(data):
    z = zipfile.ZipFile(io.BytesIO(data))
    return {n: z.read(n) for n in z.namelist()}


def info(data):
    p = parts(data)
    doc = p["word/document.xml"].decode("utf-8")
    rels = p["word/_rels/document.xml.rels"].decode("utf-8")
    return {"media": sorted(n for n in p if n.startswith("word/media/")), "embeds": re.findall(r'r:embed="([^"]+)"', doc),
            "imgrels": re.findall(r'Id="([^"]+)" Type="[^"]+/image" Target="([^"]+)"', rels), "docpr": re.findall(r'<wp:docPr id="(\d+)"', doc),
            "ct": p["[Content_Types].xml"].decode("utf-8"), "p": p}


check("시험 문서 형식", P.validate(P.normalize(doc_of(["a.png", "b.png", "c.png"]))) is None)
# 겹침 없음 - 전처럼 그림마다 파트 · 관계
imgs = {"a.png": (A, 4, 2), "b.png": (B, 4, 2), "c.png": (png(2, 2), 2, 2)}
i0 = info(X.build(doc_of(["a.png", "b.png", "c.png"]), images=imgs))
check("겹침 없음 = 그림마다 image<n> 파트 셋(전과 같다)", i0["media"] == ["word/media/image1.png", "word/media/image2.png", "word/media/image3.png"], i0["media"])
check("겹침 없음 = 관계 셋 · r:embed 셋이 서로 다르다", len(i0["imgrels"]) == 3 and len(set(i0["embeds"])) == 3 and set(i0["embeds"]) == {r for r, _ in i0["imgrels"]}, (i0["imgrels"], i0["embeds"]))
# 같은 src 를 세 자리에
i1 = info(X.build(doc_of(["a.png", "a.png", "a.png"]), images={"a.png": (A, 4, 2)}))
check("같은 그림 세 번 = media 파트 하나", i1["media"] == ["word/media/image1.png"] and i1["p"]["word/media/image1.png"] == A, i1["media"])
check("같은 그림 세 번 = 그림 관계 하나 · r:embed 셋 모두 그 관계", len(i1["imgrels"]) == 1 and i1["embeds"] == [i1["imgrels"][0][0]] * 3, (i1["imgrels"], i1["embeds"]))
check("docPr id 는 그림마다 따로(1 · 2 · 3 - 전과 같다)", sorted(i1["docpr"]) == ["1", "2", "3"], i1["docpr"])
check("[Content_Types] 에 png 확장자", 'Extension="png"' in i1["ct"])
# src 는 다르고 바이트가 같다
i2 = info(X.build(doc_of(["a.png", "copy/a2.png", "b.png"]), images={"a.png": (A, 4, 2), "copy/a2.png": (A, 4, 2), "b.png": (B, 4, 2)}))
check("src 가 달라도 바이트가 같으면 파트 하나(A) + B = 둘", len(i2["media"]) == 2 and len(i2["imgrels"]) == 2 and len(set(i2["embeds"])) == 2, (i2["media"], i2["embeds"]))
# 바이트가 같아도 확장자가 다르면 따로(파트 이름의 확장자 = 내용 형식)
i3 = info(X.build(doc_of(["a.png", "a.jpg", "a.png"]), images={"a.png": (A, 4, 2), "a.jpg": (A, 4, 2)}))
check("확장자가 다르면 따로(png · jpg 둘)", sorted(n.rsplit(".", 1)[-1] for n in i3["media"]) == ["jpg", "png"] and len(set(i3["embeds"])) == 2, i3["media"])
# 관계 id 차례 - 겹침 없는 문서는 rId 가 그림 차례대로 이어진다(겹침이 있으면 그 뒤 관계 번호만 당겨진다)
nums = [int(r[3:]) for r, _ in i0["imgrels"]]
check("겹침 없음 = 그림 관계 id 가 차례대로 이어진다", nums == sorted(nums) and nums[-1] - nums[0] == 2, nums)

print(f"\n{N[0] - len(FAILS)}/{N[0]} 통과" + (f" · 실패: {FAILS}" if FAILS else ""))
sys.exit(1 if FAILS else 0)
