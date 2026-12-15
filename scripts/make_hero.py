"""홈 상단 사진과 공유용 대표 이미지(og-default.jpg)를 만든다.

원본: assets/home-hero.jpg (사이트에는 올라가지 않음)
결과: images/home-hero.webp, images/home-hero-640.webp, images/og-default.jpg
실행: NODE_PATH=$(npm root -g) python3 scripts/make_hero.py  (Pillow, Node Playwright 필요)
"""
import base64, json, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC, OUT = ROOT / "assets" / "home-hero.jpg", ROOT / "images"
SITE = json.loads((ROOT / "site.json").read_text(encoding="utf-8"))

JS = r"""const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();
const p=await b.newPage({viewport:{width:1200,height:630}});await p.goto('file://'+process.argv[2]);
await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(300);await p.screenshot({path:process.argv[3]});await b.close()})();"""


def main():
    im = Image.open(SRC).convert("RGB")
    for w, name in ((im.width, "home-hero.webp"), (640, "home-hero-640.webp")):
        im.resize((w, round(im.height * w / im.width)), Image.LANCZOS).save(OUT / name, "WEBP", quality=80, method=6)
    data = base64.b64encode(SRC.read_bytes()).decode()
    html = f"""<!doctype html><meta charset=utf-8>
<link rel=stylesheet href="https://fonts.googleapis.com/css2?family=Gowun+Batang:wght@700&family=Noto+Sans+KR:wght@500&display=block">
<style>body{{margin:0;width:1200px;height:630px;overflow:hidden;background:#0c0707;font-family:'Noto Sans KR',sans-serif}}
.bg{{position:absolute;inset:0;background:url(data:image/jpeg;base64,{data}) center 60%/cover}}
.sh{{position:absolute;inset:0;background:linear-gradient(90deg,rgba(12,7,7,.92) 0%,rgba(12,7,7,.6) 45%,rgba(12,7,7,.1) 80%),linear-gradient(0deg,rgba(12,7,7,.7),transparent 45%)}}
.t{{position:absolute;left:72px;bottom:80px;color:#efe6e3}}
.k{{color:#f2c14e;font-size:24px;letter-spacing:.32em;font-weight:500;margin-bottom:18px}}
h1{{margin:0;font:700 96px/1.05 'Gowun Batang',serif;color:#efe6e3}}h1 b{{color:#dc4a3f}}
p{{margin:18px 0 0;font-size:32px;opacity:.9}}.bar{{width:88px;height:4px;background:#dc4a3f;margin:26px 0 0;border-radius:2px}}</style>
<div class=bg></div><div class=sh></div><div class=t><div class=k>GANGSEO · ROOM LOUNGE</div>
<h1>{SITE['title'][:2]}<b>{SITE['title'][2:]}</b></h1><p>{SITE['tagline']}</p><div class=bar></div></div>"""
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp); (t / "og.html").write_text(html, encoding="utf-8"); (t / "r.js").write_text(JS)
        subprocess.run(["node", str(t / "r.js"), str(t / "og.html"), str(t / "og.png")], check=True)
        Image.open(t / "og.png").convert("RGB").save(OUT / "og-default.jpg", "JPEG", quality=84, optimize=True, progressive=True)
    for n in ("home-hero.webp", "home-hero-640.webp", "og-default.jpg"):
        print(n, (OUT / n).stat().st_size // 1024, "KB")


if __name__ == "__main__":
    sys.exit(main())
