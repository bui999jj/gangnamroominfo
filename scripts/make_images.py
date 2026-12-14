#!/usr/bin/env python3
"""지역별 일러스트를 images/<슬러그>-1.webp ~ -5.webp 로 만듭니다.
필요: Node.js + Playwright(Chromium), Python Pillow.
사용법: python3 scripts/make_images.py"""
import io, json, subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "art"))
from scenes import AREAS, svg  # noqa: E402
from PIL import Image  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "images"
JS = """
const {chromium}=require('playwright');const fs=require('fs');
(async()=>{const jobs=JSON.parse(fs.readFileSync(process.argv[2]));const b=await chromium.launch();
const p=await b.newPage({viewport:{width:1200,height:800}});
for(const j of jobs){await p.setViewportSize({width:j.w||1200,height:j.h||800});await p.setContent('<style>body{margin:0}</style>'+fs.readFileSync(j.svg,'utf8'));await p.screenshot({path:j.png});}
await b.close();})();
"""


def main():
    OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp); jobs = []
        for slug in AREAS:
            for i in range(5):
                s = t / f"{slug}-{i+1}.svg"; s.write_text(svg(slug, i), encoding="utf-8")
                jobs.append({"svg": str(s), "png": str(t / f"{slug}-{i+1}.png"), "out": str(OUT / f"{slug}-{i+1}.webp")})
        # 공유용 대표 이미지(1200x630): 홈 상단 그림 + 사이트 이름
        sys.path.insert(0, str(ROOT / "scripts")); import build
        og = (f'<div style="position:relative;width:1200px;height:630px;overflow:hidden;background:#140a10">'
              f'<div style="position:absolute;inset:0">{build.hero_svg().replace("<svg ", "<svg width=1200 height=630 ", 1)}</div>'
              f'<div style="position:absolute;left:64px;bottom:72px;color:#f6ece9;font:700 84px/1.05 serif">{build.SITE["title"]}'
              f'<div style="font:400 30px/1.4 sans-serif;opacity:.85;margin-top:14px">{build.SITE["tagline"]}</div></div></div>')
        (t / "og.svg").write_text(og, encoding="utf-8")
        jobs.append({"svg": str(t / "og.svg"), "png": str(t / "og.png"), "out": str(OUT / "og-default.jpg"), "w": 1200, "h": 630})
        (t / "jobs.json").write_text(json.dumps(jobs)); (t / "r.js").write_text(JS)
        subprocess.run(["node", str(t / "r.js"), str(t / "jobs.json")], check=True)
        for j in jobs:
            im = Image.open(j["png"]).convert("RGB")
            if j["out"].endswith(".jpg"): im.save(j["out"], "JPEG", quality=82, optimize=True, progressive=True)
            else: im.save(j["out"], "WEBP", quality=78, method=6)
    total = sum(f.stat().st_size for f in OUT.glob("*.*"))
    print(f"이미지 {len(jobs)}장 생성 → images/ ({total/1024:.0f} KB)")


if __name__ == "__main__":
    main()
