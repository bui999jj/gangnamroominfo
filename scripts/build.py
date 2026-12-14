#!/usr/bin/env python3
"""content/ 의 Markdown 파일을 WordPress 가져오기(WXR 1.2) 파일로 변환합니다.

사용법:  python3 scripts/build.py            # dist/wordpress-import.xml 생성
         python3 scripts/build.py --check    # SEO 점검만 (오류가 있으면 종료 코드 1)
외부 패키지 없이 Python 3.8+ 표준 라이브러리만 사용합니다.
"""
import datetime, html, json, re, sys, urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = json.loads((ROOT / "site.json").read_text(encoding="utf-8"))
OUT = ROOT / "dist" / "wordpress-import.xml"


# ---------- front matter ----------
def parse_front_matter(text, path):
    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, re.S)
    if not m:
        sys.exit(f"{path}: 파일 맨 위에 --- 로 감싼 front matter가 없습니다")
    meta = {}
    for line in m.group(1).splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        key, _, val = line.partition(":")
        val = val.strip()
        if val.startswith("[") and val.endswith("]"):
            val = [v.strip().strip('"\'') for v in val[1:-1].split(",") if v.strip()]
        else:
            val = val.strip('"\'')
        meta[key.strip()] = val
    return meta, m.group(2)


# ---------- markdown -> gutenberg blocks ----------
def inline(s):
    s = html.escape(s, quote=False)
    s = s.replace("{{phone}}", SITE["phone"])
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: f'<a href="{link(m.group(2))}">{m.group(1)}</a>', s)
    return s


def link(href):
    if href.startswith("/"):  # 내부 링크: /슬러그/
        return urllib.parse.quote(href, safe="/#-")
    return html.escape(href, quote=True)


def heading(level, text):
    attr = "" if level == 2 else f' {{"level":{level}}}'
    return (f'<!-- wp:heading{attr} -->\n<h{level} class="wp-block-heading">{inline(text)}</h{level}>\n'
            f"<!-- /wp:heading -->")


def lst(items, ordered):
    tag = "ol" if ordered else "ul"
    attr = ' {"ordered":true}' if ordered else ""
    lis = "".join(f"<!-- wp:list-item -->\n<li>{inline(i)}</li>\n<!-- /wp:list-item -->\n" for i in items)
    return f'<!-- wp:list{attr} -->\n<{tag} class="wp-block-list">{lis}</{tag}>\n<!-- /wp:list -->'


def tel_button():
    p = SITE["phone"]
    return ('<!-- wp:buttons -->\n<div class="wp-block-buttons"><!-- wp:button -->\n'
            f'<div class="wp-block-button"><a class="wp-block-button__link wp-element-button" href="tel:{p}">'
            f"{p} 전화 문의</a></div>\n<!-- /wp:button --></div>\n<!-- /wp:buttons -->")


IMAGE_PREFIX = SITE.get("image_base", "")


def image_url(name):
    return IMAGE_PREFIX + urllib.parse.quote(name)


def image_block(name, alt, caption):
    cap = f'<figcaption class="wp-element-caption">{inline(caption)}</figcaption>' if caption else ""
    return (f'<!-- wp:image {{"sizeSlug":"large"}} -->\n<figure class="wp-block-image size-large">'
            f'<img src="{image_url(name)}" alt="{html.escape(alt, quote=True)}"/>{cap}</figure>\n<!-- /wp:image -->')


def images_in(md):
    return re.findall(r'^!\[([^\]]*)\]\(([^)\s]+)', md, re.M)


def to_blocks(md):
    out, para, items, ordered = [], [], [], False

    def flush():
        nonlocal para, items
        if para:
            out.append(f"<!-- wp:paragraph -->\n<p>{inline(' '.join(para))}</p>\n<!-- /wp:paragraph -->")
            para = []
        if items:
            out.append(lst(items, ordered))
            items = []

    for raw in md.splitlines():
        line = raw.strip()
        if not line:
            flush(); continue
        m = re.match(r'^!\[([^\]]*)\]\(([^)\s]+)(?:\s+"([^"]*)")?\)$', line)
        if m:
            flush(); out.append(image_block(m.group(2), m.group(1), m.group(3) or "")); continue
        if line == "::tel::":
            flush(); out.append(tel_button()); continue
        if line.startswith("::shortcode "):
            flush(); out.append(f"<!-- wp:shortcode -->\n{line[12:].rstrip(':').strip()}\n<!-- /wp:shortcode -->"); continue
        m = re.match(r"^(#{1,4})\s+(.*)$", line)
        if m:
            flush(); out.append(heading(len(m.group(1)), m.group(2))); continue
        m = re.match(r"^(-|\d+\.)\s+(.*)$", line)
        if m:
            if para: flush()
            is_ol = m.group(1) != "-"
            if items and is_ol != ordered: flush()
            ordered = is_ol; items.append(m.group(2)); continue
        if items: flush()
        para.append(line)
    flush()
    return "\n\n".join(out)


def plain_text(md):
    """본문 글자 수(공백 포함, 마크업·링크 주소 제외)를 세기 위한 텍스트."""
    t = re.sub(r"^(::|!\[).*$", "", md, flags=re.M)
    t = re.sub(r"\]\([^)]*\)", "", t)          # 링크 주소 제거
    t = re.sub(r"^(#{1,4}|-|\d+\.)\s+", "", t, flags=re.M)
    t = t.replace("**", "").replace("[", "")
    return re.sub(r"\s+", " ", t).strip()


# ---------- load ----------
def load():
    docs = []
    for kind in ("pages", "posts"):
        for p in sorted((ROOT / "content" / kind).glob("*.md")):
            meta, body = parse_front_matter(p.read_text(encoding="utf-8"), p)
            meta["type"] = "page" if kind == "pages" else "post"
            meta["body"] = body
            meta["file"] = p.relative_to(ROOT).as_posix()
            meta.setdefault("slug", p.stem)
            docs.append(meta)
    return docs


# ---------- SEO 점검 ----------
def check(docs):
    seo, errors, warns = SITE["seo"], [], []
    slugs = {d["slug"] for d in docs}
    cats = {c["name"] for c in SITE["categories"]}
    for d in docs:
        f, kw, desc = d["file"], d.get("focus_keyword", ""), d.get("meta_description", "")
        if not d.get("title"):
            errors.append(f"{f}: title 없음")
        if d.get("skip_seo") == "true":
            continue
        if not kw:
            errors.append(f"{f}: focus_keyword 없음")
        if not (seo["meta_min"] <= len(desc) <= seo["meta_max"]):
            warns.append(f"{f}: meta_description {len(desc)}자 (권장 {seo['meta_min']}~{seo['meta_max']}자)")
        k = kw.replace(" ", "")
        if k and k not in desc.replace(" ", ""):
            warns.append(f"{f}: meta_description에 키워드 '{kw}' 없음")
        first = next((l for l in d["body"].splitlines() if l.strip() and not l.startswith(("#", "::"))), "")
        if k and k not in first.replace(" ", ""):
            warns.append(f"{f}: 첫 문단에 키워드 '{kw}' 없음")
        n = len(plain_text(d["body"]))
        need = seo["min_chars_page" if d["type"] == "page" else "min_chars_post"]
        if n < need:
            warns.append(f"{f}: 본문 {n}자(공백 포함) (권장 {need}자 이상)")
        if body_h1 := re.findall(r"^# ", d["body"], re.M):
            warns.append(f"{f}: 본문에 H1(#) {len(body_h1)}개 — 제목이 이미 H1이므로 ## 부터 쓰세요")
        for c in d.get("categories", []) if isinstance(d.get("categories"), list) else []:
            if c not in cats:
                errors.append(f"{f}: site.json에 없는 카테고리 '{c}'")
        for href in re.findall(r"\]\((/[^)]+)\)", d["body"]):
            s = href.split("#")[0].strip("/").split("/")[-1]
            if s and s not in slugs:
                errors.append(f"{f}: 내부 링크 대상 없음 {href}")
        if d.get("parent") and d["parent"] not in slugs:
            errors.append(f"{f}: 부모 페이지 '{d['parent']}' 없음")
        imgs = images_in(d["body"])
        for alt, name in imgs:
            if not (ROOT / "images" / name).exists():
                errors.append(f"{f}: 이미지 파일 없음 images/{name}")
            if not alt.strip():
                errors.append(f"{f}: 이미지 alt 없음 {name}")
        if imgs and k and not any(k in a.replace(" ", "") for a, _ in imgs):
            warns.append(f"{f}: 이미지 alt 중 키워드 '{kw}'가 들어간 것이 없음")
    for item in menu_items():
        if item["page"] not in slugs:
            errors.append(f"site.json 메뉴: 페이지 '{item['page']}' 없음")
    for w in warns: print("경고:", w)
    for e in errors: print("오류:", e)
    print(f"점검 완료: 문서 {len(docs)}개, 오류 {len(errors)}개, 경고 {len(warns)}개")
    return not errors


# ---------- WXR ----------
def cdata(s): return "<![CDATA[" + str(s).replace("]]>", "]]]]><![CDATA[>") + "]]>"
def enc(s): return urllib.parse.quote(s, safe="-").lower()
def meta_xml(k, v): return f"\t\t<wp:postmeta><wp:meta_key>{cdata(k)}</wp:meta_key><wp:meta_value>{cdata(v)}</wp:meta_value></wp:postmeta>\n"


def menu_items():
    """메뉴 항목을 (하위 항목 포함) 순서대로 펼칩니다. parent 는 상위 항목의 page."""
    out = []
    for it in SITE["menu"]["items"]:
        out.append({**it, "parent": None})
        for ch in it.get("children", []):
            out.append({**ch, "parent": it["page"]})
    return out


def as_list(v): return v if isinstance(v, list) else ([v] if v else [])


def build(docs):
    base = SITE["base_url"].rstrip("/")
    stamp = "2026-12-08 12:00:00"
    items, ids, pid = [], {}, 1000
    tags = sorted({t for d in docs for t in as_list(d.get("tags"))})
    for d in docs:
        pid += 1; ids[d["slug"]] = pid
    att_id = 5000
    for d in docs:
        pid = ids[d["slug"]]
        date = d.get("date") or stamp
        terms = "".join(f'\t\t<category domain="category" nicename="{enc(c)}">{cdata(c)}</category>\n' for c in as_list(d.get("categories")))
        terms += "".join(f'\t\t<category domain="post_tag" nicename="{enc(t)}">{cdata(t)}</category>\n' for t in as_list(d.get("tags")))
        meta = ""
        if d.get("focus_keyword"): meta += meta_xml("_yoast_wpseo_focuskw", d["focus_keyword"])
        if d.get("meta_description"): meta += meta_xml("_yoast_wpseo_metadesc", d["meta_description"])
        if d.get("seo_title"): meta += meta_xml("_yoast_wpseo_title", d["seo_title"])
        for n, (alt, name) in enumerate(images_in(d["body"])):
            att_id += 1
            if n == 0: meta += meta_xml("_thumbnail_id", str(att_id))
            url = image_url(name)
            items.append(f"""	<item>
		<title>{cdata(alt)}</title>
		<link>{html.escape(url)}</link>
		<dc:creator>{cdata(SITE['author'])}</dc:creator>
		<guid isPermaLink="false">{html.escape(url)}</guid>
		<content:encoded>{cdata('')}</content:encoded>
		<excerpt:encoded>{cdata(alt)}</excerpt:encoded>
		<wp:post_id>{att_id}</wp:post_id>
		<wp:post_date>{cdata(d.get('date') or stamp)}</wp:post_date>
		<wp:post_name>{cdata(enc(Path(name).stem))}</wp:post_name>
		<wp:status>{cdata('inherit')}</wp:status>
		<wp:post_parent>{pid}</wp:post_parent>
		<wp:post_type>{cdata('attachment')}</wp:post_type>
		<wp:attachment_url>{cdata(url)}</wp:attachment_url>
{meta_xml('_wp_attachment_image_alt', alt)}	</item>
""")
        items.append(f"""	<item>
		<title>{cdata(d['title'])}</title>
		<dc:creator>{cdata(SITE['author'])}</dc:creator>
		<content:encoded>{cdata(to_blocks(d['body']))}</content:encoded>
		<excerpt:encoded>{cdata(d.get('excerpt', ''))}</excerpt:encoded>
		<wp:post_id>{pid}</wp:post_id>
		<wp:post_date>{cdata(date)}</wp:post_date>
		<wp:post_date_gmt>{cdata(date)}</wp:post_date_gmt>
		<wp:comment_status>{cdata('closed')}</wp:comment_status>
		<wp:ping_status>{cdata('closed')}</wp:ping_status>
		<wp:post_name>{cdata(enc(d['slug']))}</wp:post_name>
		<wp:status>{cdata(d.get('status', SITE['default_status']))}</wp:status>
		<wp:post_parent>{ids.get(d.get('parent'), 0)}</wp:post_parent>
		<wp:menu_order>{d.get('menu_order', 0)}</wp:menu_order>
		<wp:post_type>{cdata(d['type'])}</wp:post_type>
		<wp:post_password>{cdata('')}</wp:post_password>
		<wp:is_sticky>0</wp:is_sticky>
{terms}{meta}	</item>
""")
    menu = SITE["menu"]
    pid = max(ids.values()) if ids else 1000
    menu_ids = {}
    for order, it in enumerate(menu_items(), 1):
        pid += 1
        menu_ids[it["page"]] = pid
        m = {"_menu_item_type": "post_type", "_menu_item_menu_item_parent": str(menu_ids.get(it["parent"], 0)),
             "_menu_item_object_id": str(ids[it["page"]]), "_menu_item_object": "page",
             "_menu_item_target": "", "_menu_item_classes": 'a:1:{i:0;s:0:"";}', "_menu_item_xfn": "", "_menu_item_url": ""}
        items.append(f"""	<item>
		<title>{cdata(it['label'])}</title>
		<dc:creator>{cdata(SITE['author'])}</dc:creator>
		<content:encoded>{cdata('')}</content:encoded>
		<wp:post_id>{pid}</wp:post_id>
		<wp:post_date>{cdata(stamp)}</wp:post_date>
		<wp:post_name>{cdata(f"{menu['slug']}-{order}")}</wp:post_name>
		<wp:status>{cdata('publish')}</wp:status>
		<wp:menu_order>{order}</wp:menu_order>
		<wp:post_type>{cdata('nav_menu_item')}</wp:post_type>
		<category domain="nav_menu" nicename="{menu['slug']}">{cdata(menu['name'])}</category>
{''.join(meta_xml(k, v) for k, v in m.items())}	</item>
""")
    cats = "".join(f"\t<wp:category><wp:term_id>{i}</wp:term_id><wp:category_nicename>{cdata(enc(c['slug']))}</wp:category_nicename>"
                   f"<wp:category_parent>{cdata('')}</wp:category_parent><wp:cat_name>{cdata(c['name'])}</wp:cat_name></wp:category>\n"
                   for i, c in enumerate(SITE["categories"], 1))
    tagx = "".join(f"\t<wp:tag><wp:term_id>{i}</wp:term_id><wp:tag_slug>{cdata(enc(t))}</wp:tag_slug><wp:tag_name>{cdata(t)}</wp:tag_name></wp:tag>\n"
                   for i, t in enumerate(tags, 100))
    navterm = (f"\t<wp:term><wp:term_id>300</wp:term_id><wp:term_taxonomy>{cdata('nav_menu')}</wp:term_taxonomy>"
               f"<wp:term_slug>{cdata(menu['slug'])}</wp:term_slug><wp:term_name>{cdata(menu['name'])}</wp:term_name></wp:term>\n")
    return f"""<?xml version="1.0" encoding="UTF-8" ?>
<rss version="2.0" xmlns:excerpt="http://wordpress.org/export/1.2/excerpt/" xmlns:content="http://purl.org/rss/1.0/modules/content/" xmlns:wfw="http://wellformedweb.org/CommentAPI/" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:wp="http://wordpress.org/export/1.2/">
<channel>
	<title>{html.escape(SITE['title'])}</title>
	<link>{base}</link>
	<description>{html.escape(SITE['tagline'])}</description>
	<language>{SITE['language']}</language>
	<wp:wxr_version>1.2</wp:wxr_version>
	<wp:base_site_url>{base}</wp:base_site_url>
	<wp:base_blog_url>{base}</wp:base_blog_url>
	<wp:author><wp:author_id>1</wp:author_id><wp:author_login>{cdata(SITE['author'])}</wp:author_login><wp:author_email>{cdata('')}</wp:author_email><wp:author_display_name>{cdata(SITE['author'])}</wp:author_display_name></wp:author>
{cats}{tagx}{navterm}{''.join(items)}</channel>
</rss>
"""


def main():
    docs = load()
    ok = check(docs)
    if "--check" in sys.argv:
        sys.exit(0 if ok else 1)
    if not ok:
        sys.exit("오류를 고친 뒤 다시 실행하세요.")
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(build(docs), encoding="utf-8")
    import xml.etree.ElementTree as ET; ET.parse(OUT)  # XML 유효성 확인
    print(f"생성: {OUT.relative_to(ROOT)} ({OUT.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
