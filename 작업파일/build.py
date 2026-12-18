"""src.html + 이미지 + feed.json → ../올릴파일/index.html (사진은 올릴파일/img/ 에 따로)"""
import hashlib, io, json, shutil
from datetime import date
from pathlib import Path
from PIL import Image

here = Path(__file__).parent
_imgs = here.parent / "올릴파일" / "img"
_imgs.mkdir(parents=True, exist_ok=True)
def b64(path, fmt, size, **kw):  # 그림을 /img/ 에 따로 된 파일로 저장하고 주소+크기를 돌려준다 (예전엔 페이지 안에 통째로 넣었음)
    im = Image.open(path)
    if fmt == "WEBP" and im.mode not in ("RGB", "RGBA"):
        im = im.convert("RGB")
    im.thumbnail(size)
    f = _imgs / f"{Path(path).stem}.{fmt.lower()}"
    b = io.BytesIO(); im.save(b, fmt, **kw); f.write_bytes(b.getvalue())
    v = hashlib.md5(b.getvalue()).hexdigest()[:8]  # 그림이 바뀌면 주소도 바뀌어 옛 그림이 남지 않게
    return f'/img/{f.name}?v={v}" width="{im.width}" height="{im.height}'

s = (here / "src.html").read_text(encoding="utf-8")
s = s.replace("{{DOC}}", b64(here / "img/doctor.png", "WEBP", (700, 1050), quality=88))
s = s.replace("{{LOGO}}", b64(here / "img/logo.png", "PNG", (420, 80), optimize=True))
s = s.replace('src="{{MAP}}"', 'loading="lazy" src="{{MAP}}"').replace("{{MAP}}", b64(here / "img/map.jpg", "WEBP", (1100, 1100), quality=82))
for i in range(1, 8):
    s = s.replace(f'src="{{{{WHO{i}}}}}"', f'loading="lazy" src="{{{{WHO{i}}}}}"').replace(f"{{{{WHO{i}}}}}", b64(here / f"img/who{i}.png", "WEBP", (160, 160), quality=85))
for k in "AB":
    s = s.replace(f'src="{{{{Q3{k}}}}}"', f'loading="lazy" src="{{{{Q3{k}}}}}"').replace(f"{{{{Q3{k}}}}}", b64(here / f"img/q3_{k.lower()}.png", "WEBP", (566, 632), quality=85))
s = s.replace('src="{{SYMIMG}}"', 'loading="lazy" src="{{SYMIMG}}"').replace("{{SYMIMG}}", b64(here / "img/symptoms.png", "WEBP", (1300, 1500), quality=82))
assert "data:image" not in s
s = s.replace("{{FEED}}", (here / "feed.json").read_text(encoding="utf-8"))
# 영상·블로그 목록을 글로 미리 넣어 둔다(검색엔진·AI는 스크립트를 안 돌릴 수 있음) — 화면에선 스크립트가 같은 모양으로 다시 그림
import html as _h
_f = json.loads((here / "feed.json").read_text(encoding="utf-8")); _e = lambda x: _h.escape(str(x))
s = s.replace('<div class="yt-list" id="yt-list"></div>', '<div class="yt-list" id="yt-list">' + "".join(
    f'<button class="yt-item" data-id="{_e(v["id"])}"><img src="https://i.ytimg.com/vi/{_e(v["id"])}/hqdefault.jpg" alt="{_e(v["title"])} 영상" loading="lazy"><span>{_e(v["title"])}</span></button>' for v in _f["videos"]) + '</div>', 1)
s = s.replace('<div class="posts" id="posts"></div>', '<div class="posts" id="posts">' + "".join(
    f'<a class="post" href="{_e(p["link"])}" target="_blank" rel="noopener"><img class="th" src="{_e(p["image"])}" referrerpolicy="no-referrer" alt="{_e(p["title"])} 블로그 대표 사진" loading="lazy"><div class="bd"><time>{_e(p["date"])}</time><h3>{_e(p["title"])}</h3><p>{_e(p["summary"])}</p></div></a>' for p in _f["blog"][:3]) + '</div>', 1)
assert s.count('class="yt-item"') >= len(_f["videos"])
# 공지사항: 블로그 '병원 안내' 글 (update_feed.py가 feed.json notice에 넣음)
import urllib.request
(here.parent / "올릴파일" / "notice").mkdir(parents=True, exist_ok=True)
def _nimg(url, name):  # 블로그 그림을 홈페이지에 한 번만 내려받아 둔다
    f = here.parent / "올릴파일" / "notice" / f"{name}.webp"
    if not f.exists():
        try:
            im = Image.open(here / url) if not url.startswith("http") else Image.open(io.BytesIO(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Referer": "https://blog.naver.com/"}), timeout=20).read()))
            im = im.convert("RGB"); im.thumbnail((900, 2400)); im.save(f, "WEBP", quality=82)
        except Exception as e:
            print("공지 그림 실패:", e); return ""
    return f"/notice/{f.name}"
def _nbody(n):
    out, k = [], 0
    for x in n.get("body", []):
        if x["t"] == "p":
            out.append("<p>" + _e(x["v"]).replace("\n", "<br>") + "</p>")
        elif x["t"] == "a":
            out.append(f'<p><a class="nt-link" href="{_e(x["href"])}" target="_blank" rel="noopener">{_e(x["v"])} →</a></p>')
        elif x["t"] == "img":
            k += 1; src = _nimg(x["v"], _nid(n) + f"_{k}")
            if src: out.append(f'<img src="{src}" alt="{_e(n["title"])} 안내 그림 {k}" loading="lazy">')
    return "".join(out)
_nid = lambda n: n.get("id") or n["link"].rsplit("/", 1)[1]
# 홈페이지 전용 공지(notice_manual.json)를 블로그 공지와 합쳐 날짜순으로 — until 지나면 뺀다
_man = [n for n in json.loads((here / "notice_manual.json").read_text(encoding="utf-8")) if n.get("until", "9999") >= date.today().isoformat()]
_f["notice"] = sorted(_man + _f.get("notice", []), key=lambda n: n["date"], reverse=True)
s = s.replace('<div class="nt-list" id="notice"></div>', '<ul class="nt-list" id="notice">' + "".join(
    f'<li><a href="/notice/{_nid(n)}/"><time>{_e(n["date"])}</time><span>{_e(n["title"])}</span></a></li>' for n in _f.get("notice", [])[:3]) + '</ul>', 1)
# 구조화 데이터(스키마): 치료방법 카드·자주 묻는 질문을 화면 글에서 그대로 뽑아 넣는다 — 화면을 고치면 스키마도 같이 바뀜
import re, html as H
def txt(x):  # 화면 글 → 스키마 글. 줄바꿈·칸·항목 이름 뒤가 붙지 않게 띄어 씀
    x = re.sub(r"(<li[^>]*>\s*<b>[^<]*)</b>(?=\s*<span|[^<\s])", r"\1: </b>", x)
    x = re.sub(r"(<(?:li|span)[^>]*>\s*<em>[^<]*)</em>", r"\1: </em>", x)  # <li><b>정신건강</b>우울증 → 정신건강: 우울증
    x = re.sub(r"(<t[dh][^>]*>[^<]+)<b>", r"\1 <b>", x)  # <td>1~2주<b>주 3회 → 1~2주 주 3회
    x = re.sub(r"<br[^>]*>|<(?:span|li|td|th|h\d|p|div|tr)\b|</(?:p|li|div|tr|td|th|h\d|ul|ol|table)>", lambda g: " " + g[0], x)
    return H.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", x))).strip()
svc = re.findall(r'<div class="tr">.*?<h3>(.*?)</h3></div><p>(.*?)</p>', s, re.S)
s = s.replace("{{SVC}}", ",".join(json.dumps({"@type": "MedicalTherapy", "name": txt(n), "description": txt(d)}, ensure_ascii=False) for n, d in svc))
hfaq = re.findall(r'<summary><span class="q">Q\d+</span>(.*?)</summary><div class="a">(.*?)</div></details>', s, re.S)
s = s.replace("{{HOMEFAQ}}", ",".join(json.dumps({"@type": "Question", "name": txt(q), "acceptedAnswer": {"@type": "Answer", "text": txt(a)}}, ensure_ascii=False) for q, a in hfaq))
assert len(svc) >= 7 and len(hfaq) >= 5, (len(svc), len(hfaq))
json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', s, re.S).group(1))  # 문법 확인
# 영상 썸네일에 제목을 그림 설명으로 (원장님 설명 영상 칸)
s = re.sub(r'(<img src="https://i\.ytimg\.com/vi/[\w-]+/hqdefault\.jpg") alt=""( loading="lazy"><i></i></span><span class="tt">)(.*?)</span>',
           lambda g: f'{g[1]} alt="{H.escape(txt(g[3]))} 영상"{g[2]}{g[3]}</span>', s, flags=re.S)
# 소제목 이름표: id 없는 h1~h3에 글자로 된 id를 붙인다 (AI·검색이 단락을 콕 집어 가리킬 수 있게) — 화면은 그대로
def anchor(page):
    used = set(re.findall(r'\bid="([^"]+)"', page))
    def f(g):
        if "id=" in g[2] or "${" in g[3]: return g[0]
        base = re.sub(r"[^\w가-힣]+", "-", txt(re.sub(r"<br[^>]*>", " ", g[3]))).strip("-")[:40] or g[1]
        i, k = base, 2
        while i in used: i, k = f"{base}-{k}", k + 1
        used.add(i)
        return f'<{g[1]} id="{i}"{g[2]}>{g[3]}</{g[1]}>'
    return re.sub(r"<(h[1-3])\b([^>]*)>(.*?)</\1>", f, page, flags=re.S)
out = here.parent / "올릴파일"
out.mkdir(exist_ok=True)
s = anchor(s)
(out / "index.html").write_text(s, encoding="utf-8")
shutil.copy(here / "feed.json", out / "feed.json")
for f in (here / "media").iterdir():  # 첫 화면 배경 영상처럼 따로 두는 파일
    shutil.copy(f, out / f.name)
# 자율신경 전용 페이지: 홈페이지의 스타일·머리말·진료안내를 그대로 가져다 쓴다
import re
cut = lambda a, b: re.search(a + r".*?" + b, s, re.S).group(0)
faq = [
 ("자율신경실조증은 어느 병원에서 치료하나요?", "자율신경실조증은 여러 장기에 증상이 나타나 어느 과에 가야 할지 헷갈리기 쉽습니다. 사직마디의원은 자율신경 검사로 상태를 확인하고, 척추 주변에서 증상이 시작된 원인을 찾아 주사치료합니다."),
 ("검사에서 정상이라는데 자율신경 문제일 수 있나요?", "네. 자율신경실조증은 특정 장기 하나의 병이 아니어서 내시경·심전도·혈액검사가 정상으로 나오는 경우가 많습니다. 증상이 계속된다면 자율신경 균형을 살펴볼 필요가 있습니다."),
 ("자율신경 검사는 어떻게 하나요?", "옴니핏 뇌파·맥파 검사로 스트레스와 자율신경 균형 상태를 확인합니다. 앉아서 센서를 착용하고 진행하는 간단한 검사이며, 비용은 45,000원입니다."),
 ("스네피(SNEPI) 주사에 스테로이드가 들어가나요?", "아닙니다. 스네피 주사치료는 스테로이드 없이 포도당과 생리식염수만 사용합니다."),
 ("소따(SoDDA) 주사치료는 어떤 경우에 받나요?", "스트레스와 감정으로 가슴·배의 호흡근이 굳어 가슴 답답함, 화병, 속 더부룩함이 이어질 때 스네피 치료와 함께 진행합니다. 진찰 후 필요한 경우에 설명드리고 진행합니다."),
 ("치료는 몇 번 받아야 하나요?", '<p>증상이 생긴 기간과 상태에 따라 다릅니다. 보통 <b>집중치료 기간과 유지 기간으로 나누어, 3개월 동안 약 16회</b> 치료합니다. 진찰과 검사 후 치료 계획과 예상 횟수를 설명드립니다.</p>'
  '<table class="tsch"><tr><th colspan="2">1단계 집중치료 기간 (필수)</th><th colspan="2">2단계 유지 기간 (권장)</th></tr><tr><td>1~2주<b>주 3회 (6회)</b></td><td>3~4주<b>주 2회 (4회)</b></td><td>5~8주<b>주 1회 (4회)</b></td><td>9~12주<b>격주 1회 (2회)</b></td></tr></table>'
  '<p class="tnote">※ 굳어진 몸은 원래 상태로 돌아가려는 성질이 강하기 때문에, 치료 효과가 나는 1~3개월 기간 안에 치료를 꾸준히 받는 것이 중요합니다.</p>'),
 ("예약 없이 방문해도 되나요?", "예약 우선제로 운영하고 있어 네이버 예약이나 전화(051-503-0203)로 예약하시면 기다리지 않고 진료받으실 수 있습니다."),
]
faq_html = "\n".join(f'   <details{" open" if i == 0 else ""}><summary><span class="q">Q{i+1}</span>{q}</summary><div class="a">{a}</div></details>' for i, (q, a) in enumerate(faq))
faq_ld = ",".join(json.dumps({"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": txt(a)}}, ensure_ascii=False) for q, a in faq)
header = cut("<header>", "</header>").replace('href="#top"', 'href="/"')
header = re.sub(r'<a href="#([\w-]+)">', r'<a href="/#\1">', header).replace('href="/#snepi"', 'href="/autonomic/"')
sym = re.search(r'<div class="sn-sym">(.*?)\n  </div>', s, re.S).group(1).strip("\n")
vids = re.search(r'<div class="sn-vids">(.*?)\n  </div>', s, re.S).group(1).strip("\n")
a = (here / "autonomic.html").read_text(encoding="utf-8")
for k, v in {"{{CSS}}": cut("<style>", "</style>"), "{{HEADER}}": header, "{{FOOTER}}": cut("<footer>", "</footer>"),
             "{{MBAR}}": cut('<div class="mbar">', "</div>"), "{{INFO}}": cut('<section class="info"', "</section>"),
             "{{SYM}}": sym, "{{VIDS}}": vids, "{{FAQ}}": faq_html, "{{FAQLD}}": faq_ld}.items():
    a = a.replace(k, v)
a = anchor(a.replace("{{TODAY}}", date.today().isoformat()))
assert "{{" not in a, re.findall(r"\{\{\w+\}\}", a)
json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', a, re.S).group(1))  # 구조화 데이터 문법 확인
(out / "autonomic").mkdir(exist_ok=True)
(out / "autonomic" / "index.html").write_text(a, encoding="utf-8")

# 공지사항 페이지: /notice/ 목록 + /notice/글번호/ 글 하나씩 (블로그 '병원 안내' 글을 홈페이지 안에서 본다)
def npage(title, canon, inner, desc="부산 동래구 사직마디의원 공지사항 목록입니다. 휴진·진료시간 변경·주차 안내를 확인하세요.", img="/og.jpg"):
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{_e(title)} | 사직마디의원 공지사항</title>
<meta name="description" content="{_e(desc)}">
<link rel="canonical" href="https://sajikmadi.com{canon}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="사직마디의원">
<meta property="og:url" content="https://sajikmadi.com{canon}">
<meta property="og:title" content="{_e(title)}">
<meta property="og:description" content="{_e(desc)}">
<meta property="og:image" content="https://sajikmadi.com{img}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" href="/favicon.png" type="image/png">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css">
{cut("<style>", "</style>")}
</head>
<body>
{header}
<main class="ntp"><div class="wrap">
<span class="eyebrow">NOTICE</span>
{inner}
</div></main>
{cut("<footer>", "</footer>")}
{cut('<div class="mbar">', "</div>")}
</body>
</html>"""
_nts = _f.get("notice", [])
(out / "notice").mkdir(exist_ok=True)
rows = "".join(f'<li><a href="/notice/{_nid(n)}/"><span class="no">{len(_nts) - i}</span><span class="tt">{_e(n["title"])}</span><time>{_e(n["date"])}</time></a></li>' for i, n in enumerate(_nts))
(out / "notice" / "index.html").write_text(npage("공지사항", "/notice/", f'<h1>공지사항</h1><ul class="ntb">{rows}</ul>'), encoding="utf-8")
for i, n in enumerate(_nts):
    prev_ = f'<a href="/notice/{_nid(_nts[i + 1])}/">이전 글: {_e(_nts[i + 1]["title"])}</a>' if i + 1 < len(_nts) else ""
    next_ = f'<a href="/notice/{_nid(_nts[i - 1])}/">다음 글: {_e(_nts[i - 1]["title"])}</a>' if i else ""
    inner = f'<h1>{_e(n["title"])}</h1><p class="ntd">{_e(n["date"])} · 사직마디의원</p><article class="nt-body">{_nbody(n)}</article><nav class="ntn">{next_}{prev_}</nav><a class="btn btn-gr ntl" href="/notice/">목록으로</a>'
    (out / "notice" / _nid(n)).mkdir(exist_ok=True)
    _txt = " ".join(" ".join(x["v"].split()) for x in n.get("body", []) if x["t"] == "p" and not x["v"].startswith("안녕하세요"))  # 공지마다 본문 첫머리로 설명문
    _desc = (_txt[:110] + "…") if len(_txt) > 110 else (_txt or f"사직마디의원 공지사항 - {n['title']}")
    _img = (re.findall(r'src="(/notice/[^"]+)"', inner) or ["/og.jpg"])[0]
    (out / "notice" / _nid(n) / "index.html").write_text(npage(n["title"], f"/notice/{_nid(n)}/", inner, _desc, _img), encoding="utf-8")

# llms.txt: AI가 그림 데이터 없이 글만 읽어가도록 두 페이지 본문을 마크다운 글로 옮긴다 (사람 화면은 그대로)
NL = chr(10)
def md(page):
    m = re.search(r"<main.*?</main>", page, re.S).group(0)
    m = re.sub(r'<img(?![^>]*(?:ytimg|pstatic))[^>]*alt="([^"]{30,})"[^>]*>', lambda g: NL + "[그림 설명] " + g[1] + NL, m)  # 긴 설명이 있는 그림은 그 설명을 글로
    m = re.sub(r"<(script|style|svg|template)[^>]*>.*?</\1>|<img[^>]*>|<br[^>]*>", " ", m, flags=re.S)
    m = re.sub(r"<(small|em|span|i|b|div)\b", r" <\1", m)
    m = re.sub(r"</h4>", "\n", m).replace("</span>", " </span>")  # 붙어 있던 작은 글씨·번호 앞에 띄어쓰기
    m = re.sub(r"(<li>\s*<b>[^<]*)</b>", r"\1</b>: ", m)  # 굵은 항목명 뒤 내용이 붙지 않게
    m = m.replace("</em>", "</em> ")
    m = re.sub(r"<h1[^>]*>(.*?)</h1>", lambda g: f"\n\n# {txt(g[1])}\n", m, flags=re.S)
    m = re.sub(r"<h2[^>]*>(.*?)</h2>", lambda g: f"\n\n## {txt(g[1])}\n", m, flags=re.S)
    m = re.sub(r"<h3[^>]*>(.*?)</h3>", lambda g: f"\n\n### {txt(g[1])}\n", m, flags=re.S)
    m = re.sub(r"<summary[^>]*>(.*?)</summary>", lambda g: f"\n\n**{txt(g[1])}**\n", m, flags=re.S)
    m = re.sub(r"<tr[^>]*>(.*?)</tr>", lambda g: "\n- " + ": ".join(txt(c) for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", g[1], re.S)), m, flags=re.S)
    m = re.sub(r"<li[^>]*>", "\n- ", m)
    m = re.sub(r"</(p|div|li|ul|table|section|details|a|button)>", "\n", m)
    m = H.unescape(re.sub(r"<[^>]+>", "", m))
    lines = [re.sub(r"[ \t]+", " ", l).strip().replace("( ", "(").replace(" )", ")") for l in m.splitlines()]
    out = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()
    return re.sub(r"(?m)^- *$\n?", "", out)
llms = f"""# 사직마디의원 (부산 동래구 사직동)

> 부산 동래구 사직사거리의 비수술 통증·자율신경 치료 의원입니다. 목·어깨·허리·무릎 통증과 신경통증, 어지럼·두통·가슴 두근거림·소화불량·불면 같은 자율신경실조증 증상을 원인부터 찾아 치료합니다. 스네피(SNEPI)·소따(SoDDA) 주사치료는 스테로이드 없이 포도당과 생리식염수만 사용합니다.

- 주소: 부산광역시 동래구 사직북로 25-1 늘편한메디컬센터 4층 (사직사거리 금새약국 건물 4층)
- 전화: 051-503-0203
- 네이버 예약: https://m.site.naver.com/1oOQB
- 홈페이지: https://sajikmadi.com/
- 자율신경실조증 치료 안내: https://sajikmadi.com/autonomic/
- 네이버 블로그: https://blog.naver.com/sajik_madi
- 유튜브: https://www.youtube.com/channel/UC1x_DSHicJ_eYJ0CmsiFw2A

---
# 홈페이지 본문 (https://sajikmadi.com/)

{md(s)}

---
# 자율신경실조증 치료 페이지 본문 (https://sajikmadi.com/autonomic/)

{md(a)}
"""
(out / "llms.txt").write_text(llms, encoding="utf-8")

# 올릴 때마다 사이트맵 수정 날짜를 오늘로 — 검색로봇이 바뀐 걸 알게
(out / "sitemap.xml").write_text(f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>https://sajikmadi.com/</loc>
    <lastmod>{date.today().isoformat()}</lastmod>
  </url>
  <url>
    <loc>https://sajikmadi.com/autonomic/</loc>
    <lastmod>{date.today().isoformat()}</lastmod>
  </url>
  <url>
    <loc>https://sajikmadi.com/notice/</loc>
    <lastmod>{date.today().isoformat()}</lastmod>
  </url>
{"".join(f"""  <url>
    <loc>https://sajikmadi.com/notice/{_nid(n)}/</loc>
    <lastmod>{"-".join(n["date"].rstrip(".").split("."))}</lastmod>
  </url>
""" for n in _nts)}</urlset>
""", encoding="utf-8")
print("올릴파일/index.html", len(s) // 1024, "KB")
