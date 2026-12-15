# mark183_ui_test 가 남긴 zm83 슬라이드 1 을 export_pptx.py 로 내보내 a:rPr(b · i) · a:t 를 본다(①②③⑤ 의 PPTX 쪽) + check_parity -W <시험 작업 공간> zm83.
# ⑥ PowerPoint 에서 가져온 기울임(clip_paste._text) · 문서 가져오기(import_doc._runs) 글에 * 가 있어도 깨지지 않음 - 함수를 바로 부른다(Office 안 씀).
# 실행: clipx_run.py mark183_ui_test 다음에 - python.exe chk_mark183.py  (시험 잠금을 잡고 돈다 - 시험 작업 공간을 같이 쓴다)
import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
STUDIO = Path(__file__).resolve().parents[4] / "studio"
sys.path.insert(0, str(STUDIO / "tests"))
sys.path.insert(0, str(STUDIO))
WORK = Path(os.environ.get("NEXA_TEST_DIR") or Path(tempfile.gettempdir()) / "nexa-slide-tests")
USER, PROJ = WORK / "user", WORK / "projects"
WS = PROJ / "ui시험" / "slides"
ENV = {**os.environ, "NEXA_SLIDE_USER_DIR": str(USER), "NEXA_SLIDE_PROJECTS": str(PROJ), "PYTHONIOENCODING": "utf-8", "NEXA_SLIDE_WORKSPACE": str(WS)}
os.environ.update(ENV)
import testlock  # noqa: E402,F401 - 시험 작업 공간을 다른 실행과 같이 쓰지 않게
import tmpfiles  # noqa: E402

A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
ZW = str.maketrans("", "", " ​")
vis = lambda s: s.replace(" ", "⟨A⟩").replace("​", "⟨B⟩")  # noqa: E731
chk = {}

# ---------------------------------------------------------------- PPTX(①②③⑤)
with tmpfiles.temp_dir("chk183-") as d:
    out = Path(d) / "zm83.pptx"
    r = subprocess.run([sys.executable, str(STUDIO / "export_pptx.py"), "zm83", "--out", str(out)], env=ENV, capture_output=True, text=True, encoding="utf-8", errors="replace")
    print("## export rc", r.returncode, (r.stdout + r.stderr).strip()[-200:])
    with zipfile.ZipFile(out) as z:
        xml = z.read("ppt/slides/slide1.xml").decode("utf-8")
shapes = []  # 도형마다 run 목록 [{t, b, i}]
for sp in ET.fromstring(xml).iter(P + "sp"):
    rs = []
    for rr in sp.iter(A + "r"):
        rp, t = rr.find(A + "rPr"), rr.find(A + "t")
        at = dict(rp.attrib) if rp is not None else {}
        rs.append({"t": (t.text or "") if t is not None else "", "b": at.get("b") == "1", "i": at.get("i") == "1"})
    for f in sp.iter(A + "fld"):  # 쪽 번호 필드
        rs.append({"t": f.findtext(A + "t") or "", "b": False, "i": False, "fld": f.get("type")})
    if rs:
        shapes.append(rs)
joined = lambda rs: "".join(x["t"] for x in rs).translate(ZW)  # noqa: E731


def shape(pred):
    return next((rs for rs in shapes if pred(joined(rs))), [])


s1, s2, s3, s5 = shape(lambda t: "*b*" in t), shape(lambda t: t.strip() == "ab"), shape(lambda t: "입니다" in t), shape(lambda t: t.startswith("쪽"))
chk["① PPTX - 'a *b* c' 글 그대로 · 기울임 run 없음"] = joined(s1) == "a *b* c" and not any(x["i"] for x in s1)
chk["② PPTX - a 굵게 · b 기울임 둘 다"] = any(x["t"].translate(ZW) == "a" and x["b"] and not x["i"] for x in s2) and any(x["t"].translate(ZW) == "b" and x["i"] for x in s2)
chk["③ PPTX - '강조' · 'x' 기울임(한글이 붙어도 - 화면과 같음) · '[[빨강|글]]' 글 그대로"] = (
    any(x["t"].translate(ZW) == "강조" and x["i"] for x in s3) and any(x["t"].translate(ZW) == "x" and x["i"] for x in s3) and "[[빨강|글]]" in joined(s3))
chk["⑤ PPTX - '쪽 {page}X' = 쪽 번호 자리(필드 또는 1) + X · '{page}' 글이 남지 않음"] = "{page}" not in joined(s5) and joined(s5).endswith("X") and (any(x.get("fld") for x in s5) or "1X" in joined(s5))
for k, rs in (("①", s1), ("②", s2), ("③", s3), ("⑤", s5)):
    print(f"   {k} runs", [(vis(x["t"]), "b" if x["b"] else "", "i" if x["i"] else "", x.get("fld") or "") for x in rs])

# ---------------------------------------------------------------- ⑥ clip_paste · import_doc
import common  # noqa: E402
import clip_paste  # noqa: E402
import import_doc  # noqa: E402


def styled(text):
    """표기 글 → [(글, 기울임, 굵게)] (Python 해석 common.runs)."""
    out = []
    for t, st in common.runs(text):
        st = st or {}
        out.append((t.translate(ZW), bool(st.get("italic") or st.get("i")), bool(st.get("bold") or st.get("b"))))
    return out


NS = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'
tx = ET.fromstring(f'<p:txBody xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" {NS}><a:bodyPr/>'
                   '<a:p><a:r><a:rPr lang="ko-KR"/><a:t>가격 *할인* 2**3** </a:t></a:r><a:r><a:rPr lang="ko-KR" i="1"/><a:t>기울*임</a:t></a:r>'
                   '<a:r><a:rPr lang="ko-KR"/><a:t> [[s1|토큰]] {page} 끝*</a:t></a:r></a:p></p:txBody>')
res = clip_paste._text(tx, clip_paste.Theme(None))
txt = (res or {}).get("text", "")
sg = styled(txt)
plain = "".join(t for t, _i, _b in sg)
chk["⑥a clip_paste - 글 속 * · ** · [[…]] · {page} 가 표기로 읽히지 않음(글 그대로)"] = plain == "가격 *할인* 2**3** 기울*임 [[s1|토큰]] {page} 끝*" and not any(b for _t, _i, b in sg)
chk["⑥a clip_paste - 기울임 run(별이 든 '기울*임')의 별 없는 조각은 기울임으로 남음"] = any(i and t.strip() in ("기울", "임") for t, i, _b in sg) and not any(i and "할인" in t for t, i, _b in sg)
print("   ⑥a text", vis(txt), "→", sg)

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
wp = ET.fromstring(f'<w:p xmlns:w="{W_NS}"><w:r><w:t xml:space="preserve">가격 *할인* 2**3** </w:t></w:r><w:r><w:rPr><w:b/></w:rPr><w:t>굵*게</w:t></w:r>'
                   f'<w:r><w:t xml:space="preserve"> [[s1|토큰]] {{page}} 끝*</w:t></w:r></w:p>')
t6, _pics = import_doc._runs(wp, None, {}, None)
sg6 = styled(t6)
plain6 = "".join(t for t, _i, _b in sg6)
chk["⑥b import_doc - 글 속 * · ** · [[…]] · {page} 가 표기로 읽히지 않음 · 기울임 없음"] = plain6 == "가격 *할인* 2**3** 굵*게 [[s1|토큰]] {page} 끝*" and not any(i for _t, i, _b in sg6)
chk["⑥b import_doc - 굵게 run('굵*게')은 굵게로 남음"] = "".join(t for t, _i, b in sg6 if b) == "굵*게"
print("   ⑥b text", vis(t6), "→", sg6)

print("## 확인")
for k, v in chk.items():
    print(("OK  " if v else "FAIL"), k)
r = subprocess.run([sys.executable, str(STUDIO / "check_parity.py"), "-W", str(WS), "zm83"], env=ENV, capture_output=True, text=True, encoding="utf-8", errors="replace")
tail = (r.stdout + r.stderr).strip().splitlines()[-2:]
print("## check_parity -W <시험 작업 공간> zm83 rc", r.returncode, tail)
ok = all(chk.values()) and r.returncode == 0
print("## RESULT", "OK" if ok else "FAIL")
sys.exit(0 if ok else 1)
