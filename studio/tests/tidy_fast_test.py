# -*- coding: utf-8 -*-
"""정리 점검(tidy.scan)의 그림 갈래 빠르게 하기 - 동등성·성능 단위 시험(서버·포트·testlock·Chrome 없음).

    python3 studio/tests/tidy_fast_test.py

tidy.scan 이 그림마다 참조 문자열 전체를 돌며 _norm 을 다시 하던 것(그림 1378 · 참조 6만 → 77초)을 참조 색인(_ref_index)으로 바꿨다.
지우는 기능이라 결과가 글자 그대로 같아야 한다:
  1. 판정 동등성 - 옛 _referenced·_norm 을 아래에 '기준 구현'으로 그대로 옮겨 두고, 무작위 참조 집합 × 그림 경로 쌍에서 새 판정과 견준다.
  2. scan 동등성 - 가짜 작업 공간(덱·내용·.history·.trash·브랜드·그림, 경로 꼴 여러 가지)을 씨앗마다 만들어 새 scan 의 그림 항목
     (항목·차례·reason·kept·size·mtime)이 기준 구현과 완전히 같은지, scan(["image"]) 가 전체 scan 의 그림 항목과 같은지 본다.
  3. 성능 - 그림 1500 · 참조 문자열 6만 합성 자료에서 그림 갈래가 상한(LIMIT 초) 안. 옛 구현 대비 배수는 INFO(옛 것은 일부 그림만 재서 늘려 잡는다).
작업 공간은 tmpfiles.temp_dir 로 만든 가짜뿐 - 실제 작업 공간·%TEMP%/nexa-slide-tests 는 건드리지 않는다.
"""
import json
import os
import random
import re
import sys
import time
from pathlib import Path

for _s in (sys.stdout, sys.stderr): _s.reconfigure(encoding="utf-8", errors="replace")
HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO))
import tmpfiles  # noqa: E402

FAILS = []
LIMIT = 5.0  # 그림 갈래 상한(초) - 기계에 따라 흔들리지 않게 넉넉히(실측은 INFO 로)
SEEDS = list(range(1, 13))
PNG = bytes.fromhex("89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d4944415478da63f8cfc0f01f0005000201e4ae07ea0000000049454e44ae426082")


def check(name, cond, extra=""):
    print(("OK  " if cond else "FAIL"), name, "" if cond else extra)
    if not cond:
        FAILS.append(name)


# ---------- 기준 구현: 바꾸기 전 tidy.py 의 _norm · _referenced · 그림 갈래(그대로 옮김 - 고치지 않는다) ----------
def old_norm(ref):
    ref = str(ref).strip().replace("\\", "/")
    ref = re.sub(r"^\./", "", ref)
    ref = re.sub(r"[?#].*$", "", ref)
    return ref.lstrip("/")


def old_referenced(refs, rel):
    """rel(assetRoot 기준 경로)이 참조 집합에 있나 - 전체 경로·파일 이름·끝부분 일치."""
    name = rel.rsplit("/", 1)[-1]
    for r in refs:
        n = old_norm(r)
        if not n:
            continue
        if n == rel or n.endswith("/" + rel) or n == name or n.endswith("/" + name):
            return True
    return False


def old_scan_images(tidy, limit=None):
    """옛 scan 의 '3. 참조 없는 그림' 갈래(limit 이 있으면 그림 앞 limit 개만 - 성능 비교용)."""
    items = []
    DECKS, CONTENT, CONFIG, ASSET_ROOT = tidy.DECKS, tidy.CONTENT, tidy.CONFIG, tidy.ASSET_ROOT
    hist, trash = DECKS / ".history", DECKS / ".trash"
    live_json = [f for f in DECKS.glob("*.json") if not f.name.endswith(".requests.json")] if DECKS.is_dir() else []
    live_json += list(CONTENT.glob("*.json")) if CONTENT.is_dir() else []
    live_json += [f for f in Path(tidy.__file__).resolve().parent.glob("templates/*/template.json")]
    refs = tidy._refs(live_json)
    brand = CONFIG.get("brand") or {}
    for v in brand.values():
        if isinstance(v, str):
            refs.add(v)
    kept = tidy._refs([*(hist.rglob("*.json") if hist.is_dir() else []), *(trash.rglob("*.json") if trash.is_dir() else [])])
    seen = 0
    for sub in ("assets/images", "assets/import"):
        base = ASSET_ROOT / sub
        if not base.is_dir():
            continue
        for f in sorted(base.rglob("*")):
            if not f.is_file() or f.name.startswith("_"):
                continue
            if f.suffix.lower() not in tidy.IMG_EXT and f.suffix.lower() != ".mmd":
                continue
            if f.suffix.lower() == ".mmd" and f.with_suffix(".png").is_file():
                continue
            seen += 1
            if limit is not None and seen > limit:
                return items
            rel = str(f.resolve().relative_to(ASSET_ROOT.resolve())).replace("\\", "/")
            key = rel[:-4] + ".png" if f.suffix.lower() == ".mmd" else rel
            if old_referenced(refs, key):
                continue
            why = "어느 덱·내용도 쓰지 않는 그림"
            if old_referenced(kept, key):
                why += " - 백업·휴지통의 덱이 참조(되살리면 필요할 수 있음)"
            items.append({**tidy._item(f, "image", why), "kept": old_referenced(kept, key)})
    return items


# ---------- 경로·참조 변형 ----------
NAMES = ["a.png", "A.png", "b.PNG", "photo 1.jpg", "로고.png", "그림 이름.webp", "x%20y.png", "x y.png", "c.d.e.gif", "img.svg", "pic.bmp",
         "same.png", "z.jpeg", "diagram.png", "chart.mmd", "solo.mmd", "_hidden.png", "note.txt", "data.json", "아.png", "a.png.bak", "a"]
DIRS = ["assets/images", "assets/images/sub", "assets/images/깊은/폴더", "assets/import", "assets/import/deck1", "assets/images/other dir"]


def variants(rel, rng):
    """rel 하나에서 _norm 이 다루는 모든 꼴(앞뒤 빈칸 · 역슬래시 · ./ · 앞 / · ?쿼리 · #조각 · 절대 URL · 이름만 · 다른 폴더 · 대소문자 · URL 인코딩 ·
    접미만 같은 다른 이름 · 끝 / )을 만든다. 일부는 맞고 일부는 맞지 않아야 한다."""
    name = rel.rsplit("/", 1)[-1]
    stem = name.rsplit(".", 1)[0]
    out = [rel, "./" + rel, "/" + rel, "//" + rel, rel.replace("/", "\\"), ".\\" + rel.replace("/", "\\"), "  " + rel + " \t", "\n" + rel,
           rel + "?v=3", rel + "#frag", rel + "?a=1#b", "./" + rel + "?v=2", "https://cdn.example.com/x/" + rel, "http://h/" + rel + "?v=1",
           "file:///C:/ws/" + rel, "C:\\ws\\" + rel.replace("/", "\\"), name, "other/dir/" + name, "/" + name, " " + name + " ",
           rel.upper(), name.upper(), name.lower(), rel.replace(" ", "%20"), name.replace(" ", "%20"), "x" + name, name + "x",
           rel + "/", "./", "/", "", "   ", "?" + rel, "#" + name, "./?v=1", stem, "." + "/" + name, "..\\" + name, "../" + rel,
           "assets/images", rel.rsplit("/", 1)[0] + "/", "a/b/" + name + "?" + "q", "prefix-" + rel, rel[1:] if len(rel) > 1 else rel]
    rng.shuffle(out)
    return out[:rng.randint(1, len(out))]


def noise(rng):
    return rng.choice(["", " ", "title", "s1", "image", "#fff", "rgba(0,0,0,.5)", "제목 글", "?", "#", "/", "\\", "./", "a/", "x.png?v",
                       "https://example.com/", "assets/images/", "q?a.png", "#a.png", "a.png#", "?a.png", str(rng.random())])


def nest(strs, rng):
    """문자열을 덱 비슷한 중첩 JSON 에 흩는다(숫자·불·None 도 섞음 - _strings 는 문자열만)."""
    els = []
    for s in strs:
        el = rng.choice([{"type": "image", "src": s}, {"img": s, "w": 1.5}, {"props": {"bg": [s, 3, None]}}, [s, True], {"k": {"k2": [{"v": s}]}}])
        els.append(el)
    return {"title": "t", "n": 3, "ok": False, "slides": [{"id": f"s{i}", "elements": els[i::3]} for i in range(3)]}


def build_ws(ws, rng):
    """가짜 작업 공간 - 그림·덱·내용·.history·.trash·브랜드."""
    (ws / "decks").mkdir(parents=True, exist_ok=True)
    (ws / "content").mkdir(exist_ok=True)
    rels = []
    for d in DIRS:
        for n in rng.sample(NAMES, rng.randint(3, len(NAMES))):
            p = ws / d / n
            p.parent.mkdir(parents=True, exist_ok=True)
            if p.exists():
                continue  # 대소문자 구분 없는 파일 시스템(A.png ↔ a.png)
            p.write_bytes(PNG[: rng.randint(10, len(PNG))])
            rels.append(f"{d}/{n}")
    # .mmd 짝: diagram.png 옆 diagram.mmd(건너뜀) · chart.mmd / solo.mmd 는 홀로(그림 갈래가 .png 키로 본다)
    for d in DIRS:
        if (ws / d / "diagram.png").exists():
            (ws / d / "diagram.mmd").write_text("flowchart LR\n A-->B", encoding="utf-8")
    pick = lambda k: [s for r in rng.sample(rels, min(k, len(rels))) for s in variants(r.replace(".mmd", ".png") if rng.random() < .5 else r, rng)]
    for i in range(rng.randint(1, 4)):
        strs = pick(rng.randint(0, 8)) + [noise(rng) for _ in range(rng.randint(0, 20))]
        (ws / "decks" / f"d{i}.json").write_text(json.dumps(nest(strs, rng), ensure_ascii=False), encoding="utf-8")
    # requests.json 은 살아 있는 참조가 아니다(옛 규칙 그대로) - 그림 이름을 넣어 두면 차이가 드러난다
    (ws / "decks" / "d0.requests.json").write_text(json.dumps([{"attachments": [{"path": r}] for r in rels[:5]}], ensure_ascii=False), encoding="utf-8")
    (ws / "decks" / "broken.json").write_text("{깨진", encoding="utf-8")
    (ws / "content" / "c.json").write_text(json.dumps(nest(pick(3), rng), ensure_ascii=False), encoding="utf-8")
    for sub in (".history/d0", ".history/gone", ".trash"):
        (ws / "decks" / sub).mkdir(parents=True, exist_ok=True)
        (ws / "decks" / sub / f"b{rng.randint(0, 9)}.json").write_text(json.dumps(nest(pick(4) + [noise(rng)], rng), ensure_ascii=False), encoding="utf-8")
    brand = {"logo": rng.choice(variants(rng.choice(rels), rng) or [""]), "n": 3, "list": ["assets/images/a.png"]}
    (ws / "nexa-slide.json").write_text(json.dumps({"title": "가짜", "brand": brand}, ensure_ascii=False), encoding="utf-8")
    return rels, brand


def point(tidy, ws, brand):
    """tidy 모듈의 작업 공간 전역을 이 가짜 작업 공간으로."""
    tidy.WORKSPACE = tidy.ASSET_ROOT = ws.resolve()
    tidy.DECKS, tidy.CONTENT, tidy.OUT = ws / "decks", ws / "content", ws / "out"
    tidy.STATE, tidy.TIDY_DIR = tidy.OUT / ".studio", tidy.OUT / ".tidy"
    tidy.CONFIG = {"title": "가짜", "brand": brand}


def predicate_equivalence(tidy, rng_seeds):
    """판정 자체 - 무작위 참조 집합 × 경로 쌍에서 old_referenced == 새 판정."""
    n = bad = 0
    first = None
    for seed in rng_seeds:
        rng = random.Random(seed * 7919)
        for _ in range(300):
            rels = [f"{rng.choice(DIRS)}/{rng.choice(NAMES)}" for _ in range(rng.randint(1, 4))] + [rng.choice(NAMES)]
            refs = set()
            for r in rels:
                refs.update(variants(r, rng))
            refs.update(noise(rng) for _ in range(rng.randint(0, 6)))
            idx = tidy._ref_index(refs)
            for rel in rels + [f"{rng.choice(DIRS)}/{rng.choice(NAMES)}" for _ in range(6)]:
                n += 1
                if old_referenced(refs, rel) != tidy._referenced(idx, rel):
                    bad += 1
                    first = first or (rel, sorted(refs)[:10])
    check(f"판정 동등성 - {n}쌍(씨앗 {len(rng_seeds)}개) 옛 _referenced 와 같음", bad == 0, f"다름 {bad} · 첫 예 {first}")
    return n


def scan_equivalence(tidy, root):
    total_imgs = total_items = 0
    for seed in SEEDS:
        rng = random.Random(seed)
        ws = root / f"ws{seed}"
        rels, brand = build_ws(ws, rng)
        point(tidy, ws, brand)
        want = old_scan_images(tidy)
        full = tidy.scan()
        got = [i for i in full["items"] if i["category"] == "image"]
        only = tidy.scan(["image"])
        total_imgs += len(rels); total_items += len(want)
        check(f"씨앗 {seed}: 그림 {len(rels)} · 대상 {len(want)}(kept {sum(1 for i in want if i['kept'])}) 기준 구현과 글자 그대로 같음", got == want,
              f"\n  기준만 {[i['path'] for i in want if i not in got][:5]}\n  새 것만 {[i['path'] for i in got if i not in want][:5]}")
        check(f"씨앗 {seed}: scan(['image']) 항목 = 전체 scan 의 그림 항목 · 다른 범주 없음", only["items"] == got and all(i["category"] == "image" for i in only["items"]))
        check(f"씨앗 {seed}: 모르는 범주만 주면 전체와 같음", tidy.scan(["nope"])["items"] == full["items"])
    return total_imgs, total_items


def perf(tidy, root):
    rng = random.Random(4242)
    ws = root / "perf"
    imgs = []
    for i in range(1500):
        d = DIRS[i % len(DIRS)]
        p = ws / d / f"img{i:04d}.png"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(PNG)
        imgs.append(f"{d}/img{i:04d}.png")
    (ws / "decks").mkdir(parents=True, exist_ok=True)
    # 참조 6만: 그림 절반을 여러 꼴로 + 나머지는 그림이 아닌 문자열(제목·색·id 등)
    strs = []
    for r in imgs[::2]:
        strs += [r, "./" + r + "?v=2"]
    while len(strs) < 60000:
        strs.append(f"글 {len(strs)} {rng.random():.6f}" if rng.random() < .7 else f"assets/images/none{len(strs)}.png")
    for k in range(20):
        (ws / "decks" / f"p{k}.json").write_text(json.dumps(nest(strs[k::20], rng), ensure_ascii=False), encoding="utf-8")
    (ws / "decks" / ".history" / "p0").mkdir(parents=True, exist_ok=True)
    (ws / "decks" / ".history" / "p0" / "b.json").write_text(json.dumps(nest([f"kept {i}" for i in range(5000)] + imgs[1:300:2], rng)), encoding="utf-8")
    point(tidy, ws, {})
    t0 = time.perf_counter()
    rep = tidy.scan(["image"])
    t_new = time.perf_counter() - t0
    n_refs = len(tidy._refs([*ws.joinpath("decks").glob("*.json")]))
    check(f"성능: 그림 1500 · 참조 문자열 {n_refs} 에서 그림 갈래 {t_new:.2f}초 < {LIMIT}초", t_new < LIMIT)
    sample = 40
    t0 = time.perf_counter()
    old_part = old_scan_images(tidy, limit=sample)
    t_old_part = time.perf_counter() - t0
    t_old = t_old_part / sample * 1500
    new_head = [i for i in rep["items"] if i["path"] in {o["path"] for o in old_part}]
    check(f"성능 자료: 앞 {sample}개 그림의 옛 결과가 새 결과에 그대로 있음", new_head == old_part)
    print(f"INFO 옛 구현: 앞 {sample}개 {t_old_part:.2f}초 → 1500개로 늘리면 약 {t_old:.0f}초 · 새 구현 {t_new:.2f}초 · 약 {t_old / max(t_new, 1e-6):.0f}배")
    check("성능 자료: 쓰이지 않는 그림 수 = 750(절반 참조) · kept 150", len(rep["items"]) == 750 and sum(1 for i in rep["items"] if i["kept"]) == 150,
          f"{len(rep['items'])} · kept {sum(1 for i in rep['items'] if i['kept'])}")
    return t_new, t_old_part, sample, t_old, n_refs


def main():
    with tmpfiles.temp_dir("tidyfast") as root:
        ws0 = root / "boot"
        ws0.mkdir()
        (ws0 / "nexa-slide.json").write_text('{"title": "boot"}', encoding="utf-8")
        os.environ["NEXA_SLIDE_WORKSPACE"] = str(ws0)
        os.environ["NEXA_SLIDE_USER_DIR"] = str(root / "user")
        import tidy  # noqa: E402 - 작업 공간(가짜)을 정한 뒤에 불러온다(common 이 불러올 때 작업 공간을 읽는다)
        n_pairs = predicate_equivalence(tidy, SEEDS)
        imgs, items = scan_equivalence(tidy, root)
        print(f"INFO 동등성: 판정 {n_pairs}쌍 · scan 씨앗 {len(SEEDS)}개(그림 {imgs} · 대상 {items})")
        perf(tidy, root)
    print("실패:", FAILS or "없음")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
