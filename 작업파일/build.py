"""src.html + 이미지 + feed.json → ../올릴파일/index.html (사진을 파일 안에 넣어 한 파일로 만든다)"""
import base64, io, json, shutil
from datetime import date
from pathlib import Path
from PIL import Image

here = Path(__file__).parent
def b64(path, fmt, size, **kw):
    im = Image.open(path)
    if fmt == "WEBP" and im.mode not in ("RGB", "RGBA"):
        im = im.convert("RGB")
    im.thumbnail(size)
    b = io.BytesIO(); im.save(b, fmt, **kw)
    return f"data:image/{fmt.lower()};base64," + base64.b64encode(b.getvalue()).decode()

s = (here / "src.html").read_text(encoding="utf-8")
s = s.replace("{{DOC}}", b64(here / "img/doctor.png", "WEBP", (700, 1050), quality=88))
s = s.replace("{{LOGO}}", b64(here / "img/logo.png", "PNG", (420, 80), optimize=True))
s = s.replace("{{MAP}}", b64(here / "img/map.jpg", "WEBP", (1100, 1100), quality=82))
for i in range(1, 8):
    s = s.replace(f"{{{{WHO{i}}}}}", b64(here / f"img/who{i}.png", "WEBP", (160, 160), quality=85))
s = s.replace("{{SYMIMG}}", b64(here / "img/symptoms.png", "WEBP", (1300, 1500), quality=82))
s = s.replace("{{FEED}}", (here / "feed.json").read_text(encoding="utf-8"))
out = here.parent / "올릴파일"
out.mkdir(exist_ok=True)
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
 ("치료는 몇 번 받아야 하나요?", "증상이 생긴 기간과 상태에 따라 다릅니다. 진찰과 검사 후 치료 계획과 예상 횟수를 설명드립니다."),
 ("예약 없이 방문해도 되나요?", "예약 우선제로 운영하고 있어 네이버 예약이나 전화(051-503-0203)로 예약하시면 기다리지 않고 진료받으실 수 있습니다."),
]
faq_html = "\n".join(f'   <details{" open" if i == 0 else ""}><summary><span class="q">Q{i+1}</span>{q}</summary><div class="a">{a}</div></details>' for i, (q, a) in enumerate(faq))
faq_ld = ",".join(json.dumps({"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}, ensure_ascii=False) for q, a in faq)
header = cut("<header>", "</header>").replace('href="#top"', 'href="/"')
header = re.sub(r'<a href="#(\w+)">', r'<a href="/#\1">', header).replace('href="/#snepi"', 'href="/autonomic/"')
sym = re.search(r'<div class="sn-sym">(.*?)\n  </div>', s, re.S).group(1).strip("\n")
vids = re.search(r'<div class="sn-vids">(.*?)\n  </div>', s, re.S).group(1).strip("\n")
a = (here / "autonomic.html").read_text(encoding="utf-8")
for k, v in {"{{CSS}}": cut("<style>", "</style>"), "{{HEADER}}": header, "{{FOOTER}}": cut("<footer>", "</footer>"),
             "{{MBAR}}": cut('<div class="mbar">', "</div>"), "{{INFO}}": cut('<section class="info"', "</section>"),
             "{{SYM}}": sym, "{{VIDS}}": vids, "{{FAQ}}": faq_html, "{{FAQLD}}": faq_ld}.items():
    a = a.replace(k, v)
assert "{{" not in a, re.findall(r"\{\{\w+\}\}", a)
json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', a, re.S).group(1))  # 구조화 데이터 문법 확인
(out / "autonomic").mkdir(exist_ok=True)
(out / "autonomic" / "index.html").write_text(a, encoding="utf-8")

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
</urlset>
""", encoding="utf-8")
print("올릴파일/index.html", len(s) // 1024, "KB")
