#!/usr/bin/env python3
"""지역별 일러스트를 images/<슬러그>-1.webp ~ -5.webp 로 만듭니다.
필요: Node.js + Playwright(Chromium), Python Pillow.
사용법: python3 scripts/make_images.py"""
import io, json, subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "art"))
from scenes import AREAS, svg  # noqa: E402

# 일러스트 대신 실제 사진을 쓰는 페이지 (원본: assets/<페이지>/)
PHOTO_PAGES = {"가양룸사롱", "화곡룸사롱", "등촌룸사롱", "방화룸사롱", "발산룸사롱", "염창룸사롱"}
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
            if slug in PHOTO_PAGES: continue  # 실제 사진으로 바꾼 페이지는 건너뜀
            for i in range(5):
                s = t / f"{slug}-{i+1}.svg"; s.write_text(svg(slug, i), encoding="utf-8")
                jobs.append({"svg": str(s), "png": str(t / f"{slug}-{i+1}.png"), "out": str(OUT / f"{slug}-{i+1}.webp")})
        # 공유용 대표 이미지(og-default.jpg)는 scripts/make_hero.py 가 만든다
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
