# -*- coding: utf-8 -*-
"""shotmark.py 단위(서버 · 브라우저 없이) - /api/clip-png 가 찍은 그림의 '찍기 실패' 표식 읽기 · 까닭 고르기.
작은 PNG 를 직접 만들어(표준 라이브러리 - 다섯 필터 · RGB/RGBA · 배율 1/2, Pillow 가 있으면 Pillow 저장본도) 판정한다.
  python studio/tests/shotmark_check.py
"""
import io
import struct
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import shotmark  # noqa: E402

FAILS = []


def check(name, ok, extra=""):
    print(("OK  " if ok else "FAIL") + "  " + name + ("" if ok else f" → {str(extra)[:300]}"))
    if not ok:
        FAILS.append(name)


def mark_px(kind, total):
    """page.js · slide.html shotMark 와 같은 색(CSS 1px 칸 셋)"""
    t = max(0, min(4095, total))
    return [(78, 88, 83), (40 if kind == "range" else 120, 165, 90), ((t >> 6) * 4 + 2, (t & 63) * 4 + 2, 128)]


def image(w, h, scale=1, marks=None, bg=(255, 255, 255)):
    """[[픽셀]] - 흰 바탕 · marks(칸 색 목록)를 왼쪽 위에 CSS 1px = scale 픽셀로"""
    rows = [[bg] * w for _ in range(h)]
    for i, c in enumerate(marks or []):
        for y in range(scale):
            for x in range(scale):
                if i * scale + x < w and y < h:
                    rows[y][i * scale + x] = c
    return rows


def paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    return a if pa <= pb and pa <= pc else b if pb <= pc else c


def png(rows, alpha=True, ft=0):
    """표준 라이브러리 PNG 쓰기 - 모든 줄에 필터 ft"""
    h, w = len(rows), len(rows[0])
    bpp = 4 if alpha else 3
    raw, prev = bytearray(), bytes(w * bpp)
    for r in rows:
        line = bytes(v for p in r for v in (p + (255,) if alpha and len(p) == 3 else p))
        out = bytearray()
        for i, v in enumerate(line):
            a = line[i - bpp] if i >= bpp else 0
            b = prev[i]
            c = prev[i - bpp] if i >= bpp else 0
            pred = (0, a, b, (a + b) // 2, paeth(a, b, c))[ft]
            out.append((v - pred) & 255)
        raw += bytes([ft]) + out
        prev = line
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)  # noqa: E731
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6 if alpha else 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes(raw))) + chunk(b"IEND", b""))


# ① 다섯 필터 · RGB/RGBA · 배율 1/2 - 표식 종류 · 전체 수
for ft in range(5):
    for alpha in (True, False):
        for s in (1, 2):
            m = shotmark.read_mark(png(image(20, 4, s, mark_px("range", 37)), alpha, ft), s)
            check(f"범위 밖 표식 · 필터 {ft} · {'RGBA' if alpha else 'RGB'} · 배율 {s}", m == {"kind": "range", "total": 37}, m)
m = shotmark.read_mark(png(image(20, 2, 1, mark_px("err", 0)), True, 4), 1)
check("그리기 실패 표식", m == {"kind": "err", "total": 0}, m)
for t in (0, 1, 63, 64, 1999, 4095):
    m = shotmark.read_mark(png(image(8, 1, 1, mark_px("range", t))), 1)
    check(f"전체 수 {t} 가 그대로", m and m["total"] == t, m)

# ② 색이 ±2 흔들려도(색 관리 · 반올림) 읽힌다 · 많이 다르면 표식이 아니다
jit = [tuple(min(255, max(0, v + d)) for v, d in zip(c, (2, -2, 1))) for c in mark_px("range", 12)]
m = shotmark.read_mark(png(image(8, 1, 1, jit)), 1)
check("±2 흔들림도 읽힘", m == {"kind": "range", "total": 12}, m)
check("정상 그림(흰 바탕) = None", shotmark.read_mark(png(image(20, 4)), 1) is None)
check("정상 그림(내용이 왼쪽 위까지) = None", shotmark.read_mark(png(image(20, 4, 1, [(10, 20, 30), (200, 0, 0), (0, 0, 255)])), 1) is None)
bad = mark_px("range", 5)
bad[1] = (80, 165, 90)
check("종류 칸이 약속 밖 = None", shotmark.read_mark(png(image(8, 1, 1, bad)), 1) is None)
check("투명 표식 칸(알파 0) = None", shotmark.read_mark(png([[c + (0,) for c in mark_px("err", 0)] + [(255, 255, 255)] * 5], True), 1) is None)
# 배율 2 로 찍은 그림을 배율 1 로 읽어도(칸 가운데가 어긋남) 칸 0 · 1 은 겹쳐 맞지 않는다 - 잘못 읽지 않는지
m = shotmark.read_mark(png(image(20, 4, 2, mark_px("range", 3))), 1)
check("배율을 잘못 주면 표식으로 읽지 않음", m is None, m)

# ③ PNG 가 아니거나 다른 꼴 - 오류 없이 None
check("PNG 아님 = None", shotmark.read_mark(b"not a png", 1) is None)
check("빈 바이트 = None", shotmark.read_mark(b"", 1) is None)
check("None = None", shotmark.read_mark(None, 1) is None)
check("깨진 IDAT = None", shotmark.read_mark(png(image(8, 1, 1, mark_px("err", 0)))[:-30], 1) is None)
check("폭이 칸보다 좁음 = None", shotmark.read_mark(png(image(2, 1, 1, mark_px("err", 0)[:2])), 1) is None)
g16 = bytearray(png(image(8, 1)))
g16[24] = 16  # IHDR 비트 깊이 16
check("16비트 = None(오류 없이)", shotmark.read_mark(bytes(g16), 1) is None)

# ④ 까닭 글 - 화면 흰 판과 같은 말
check("쪽 범위 밖 까닭", shotmark.reason({"kind": "range", "total": 3}, "page", 5) == "5쪽이 없습니다(전체 3쪽)")
check("장 범위 밖 까닭", shotmark.reason({"kind": "range", "total": 8}, "slide", 9) == "9장이 없습니다(전체 8장)")
check("쪽 사본 실패 까닭", shotmark.reason({"kind": "err", "total": 0}, "page", 1) == "쪽 사본을 만들지 못했습니다")
check("슬라이드 그리기 실패 까닭", shotmark.reason({"kind": "err", "total": 0}, "slide", 1) == "슬라이드를 그리지 못했습니다")
check("표식 없음 = 까닭 없음", shotmark.reason(None, "page", 1) is None)

# ⑤ Pillow 가 저장한 PNG(실제 인코더의 필터 고르기)도 - 없으면 건너뜀
try:
    from PIL import Image
except ImportError:
    Image = None
if Image:
    for mode in ("RGBA", "RGB"):
        im = Image.new(mode, (300, 40), (255, 255, 255, 255) if mode == "RGBA" else (255, 255, 255))
        for i, c in enumerate(mark_px("range", 250)):
            im.putpixel((i, 0), c + ((255,) if mode == "RGBA" else ()))
        for x in range(3, 300):  # 오른쪽은 아무 무늬 - 필터를 고르게
            im.putpixel((x, 0), ((x * 7) % 256, (x * 13) % 256, (x * 29) % 256) + ((255,) if mode == "RGBA" else ()))
        b = io.BytesIO()
        im.save(b, "PNG", optimize=True)
        m = shotmark.read_mark(b.getvalue(), 1)
        check(f"Pillow {mode} 저장본", m == {"kind": "range", "total": 250}, m)
else:
    print("건너뜀  Pillow 없음 - Pillow 저장본 사례")

print("ALL PASS" if not FAILS else f"FAIL {len(FAILS)}")
sys.exit(1 if FAILS else 0)
