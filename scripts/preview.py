#!/usr/bin/env python3
"""content/ 를 실제 사이트처럼 둘러볼 수 있는 미리보기 HTML(dist/preview.html)로 만듭니다.

사용법: python3 scripts/preview.py   → 브라우저로 dist/preview.html 을 여세요.
(이미지는 ../images/ 에서 읽으므로 저장소 폴더 구조 그대로 열어야 보입니다.)
WordPress 테마 자체를 흉내 내는 것은 아니며, 메뉴·페이지·포스트 구조와 본문을 확인하는 용도입니다.
"""
import json, re, sys, urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402

ROOT, SITE = build.ROOT, build.SITE
OUT = ROOT / "dist" / "preview.html"


def main():
    img_prefix = "../images/"
    if "--img-prefix" in sys.argv:
        img_prefix = sys.argv[sys.argv.index("--img-prefix") + 1]
    docs = build.load()
    ids, front = {}, None
    pages = [d for d in docs if d["type"] == "page"]
    posts = sorted((d for d in docs if d["type"] == "post"), key=lambda d: d.get("date", ""), reverse=True)
    home = SITE["menu"]["items"][0]["page"]
    for i, d in enumerate(pages, 1):
        ids[d["slug"]] = "home" if d["slug"] == home else f"page-{i}"
    for i, d in enumerate(posts, 1):
        ids[d["slug"]] = f"post-{i}"
    cats = {c["name"]: f"cat-{i}" for i, c in enumerate(SITE["categories"], 1)}

    def html_of(d):
        h = build.to_blocks(d["body"])
        h = re.sub(r"<!--.*?-->\n?", "", h, flags=re.S)

        def fix(m):
            slug = urllib.parse.unquote(m.group(1)).strip("/").split("/")[-1]
            return f'href="#{ids.get(slug, "home")}"'
        h = re.sub(r'href="(/[^"]*)"', fix, h)
        base = SITE.get("image_base", "")
        return h.replace(f'src="{base}', f'loading="lazy" src="{img_prefix}') if base else h

    data = []
    for d in pages + posts:
        data.append({
            "id": ids[d["slug"]], "type": d["type"], "title": d["title"], "slug": d["slug"],
            "date": d.get("date", "")[:10], "seo": d.get("seo_title", ""), "desc": d.get("meta_description", ""),
            "kw": d.get("focus_keyword", ""), "file": d["file"],
            "cats": [[c, cats.get(c, "")] for c in build.as_list(d.get("categories"))],
            "tags": build.as_list(d.get("tags")), "html": html_of(d),
            "blog": d["slug"] == "blogs", "parent": ids.get(d.get("parent"), ""),
        })
    menu = [[m["label"], ids[m["page"]], [[c["label"], ids[c["page"]]] for c in m.get("children", [])]]
            for m in SITE["menu"]["items"]]
    payload = json.dumps({"site": {"title": SITE["title"], "tagline": SITE["tagline"], "phone": SITE["phone"], "url": SITE["base_url"]},
                          "menu": menu, "cats": [[c["name"], cats[c["name"]]] for c in SITE["categories"]], "docs": data},
                         ensure_ascii=False).replace("</", "<\\/")
    tpl = (Path(__file__).resolve().parent / "preview_template.html").read_text(encoding="utf-8")
    OUT.parent.mkdir(exist_ok=True)
    out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else OUT
    out.write_text(tpl.replace("__DATA__", payload).replace("__TITLE__", SITE["title"] + " 미리보기"), encoding="utf-8")
    print(f"생성: {out} ({out.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
