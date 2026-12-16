"""사진 한 장을 사이트용 WebP 두 장(큰 것·작은 것)으로 최적화한다.

python3 scripts/optimize_photo.py 원본.jpg 방화룸사롱-방화역-2번출구 [--crop 왼,위,오른,아래 (0~1 비율)]

- 위치 정보 등 메타데이터는 모두 지운다.
- 큰 사본: 가로 최대 1200px, 세로 최대 1000px, WebP 품질 74 → images/<이름>.webp
- 작은 사본: 가로 640px (원본이 640px 이하이면 생략) → images/<이름>-640.webp (휴대폰에서 자동 사용)
"""
import argparse
from pathlib import Path
from PIL import Image, ImageOps

OUT = Path(__file__).resolve().parent.parent / "images"


def fit(im, max_w, max_h):
    s = min(1, max_w / im.width, max_h / im.height)
    return im if s == 1 else im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("name"); ap.add_argument("--crop")
    a = ap.parse_args()
    im = ImageOps.exif_transpose(Image.open(a.src)).convert("RGB")
    if a.crop:
        l, t, r, b = (float(x) for x in a.crop.split(","))
        im = im.crop((round(l * im.width), round(t * im.height), round(r * im.width), round(b * im.height)))
    big = fit(im, 1200, 1000)
    big.save(OUT / f"{a.name}.webp", "WEBP", quality=74, method=6)
    names = [f"{a.name}.webp"]
    small = OUT / f"{a.name}-640.webp"
    if big.width > 640:  # 이미 640px 이하이면 작은 사본은 만들지 않는다
        fit(big, 640, 10000).save(small, "WEBP", quality=72, method=6); names.append(small.name)
    elif small.exists():
        small.unlink()
    for n in names:
        i = Image.open(OUT / n); print(f"{n}: {i.width}x{i.height}, {(OUT / n).stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
