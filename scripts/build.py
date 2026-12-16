#!/usr/bin/env python3
"""content/ 의 Markdown 을 Cloudflare Pages 용 정적 사이트(public/)로 만듭니다.

사용법:  python3 scripts/build.py           # SEO 점검 후 public/ 생성
         python3 scripts/build.py --check   # 점검만 (오류가 있으면 종료 코드 1)
외부 패키지 없이 Python 3.8+ 표준 라이브러리만 사용합니다.
"""
import datetime, hashlib, html, json, re, shutil, struct, sys, urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = json.loads((ROOT / "site.json").read_text(encoding="utf-8"))
OUT = ROOT / "public"
BASE = SITE["base_url"].rstrip("/")
esc = html.escape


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
        val = val.split(" #")[0].strip() if not val.strip().startswith(("'", '"')) else val.strip()
        if val.startswith("[") and val.endswith("]"):
            val = [v.strip().strip('"\'') for v in val[1:-1].split(",") if v.strip()]
        else:
            val = val.strip('"\'')
        meta[key.strip()] = val
    return meta, m.group(2)


def as_list(v): return v if isinstance(v, list) else ([v] if v else [])


def load():
    docs = []
    for kind in ("pages", "posts"):
        for p in sorted((ROOT / "content" / kind).glob("*.md")):
            meta, body = parse_front_matter(p.read_text(encoding="utf-8"), p)
            meta.update(type="page" if kind == "pages" else "post", body=body,
                        file=p.relative_to(ROOT).as_posix(), mtime=p.stat().st_mtime)
            meta.setdefault("slug", p.stem)
            docs.append(meta)
    for d in docs:
        if d["slug"] == SITE["home"]:
            d["url"] = "/"
        elif d.get("parent"):
            d["url"] = f"/{d['parent']}/{d['slug']}/"
        else:
            d["url"] = f"/{d['slug']}/"
    return docs


# ---------- images ----------
def image_size(path):
    """WebP/PNG/JPEG 크기를 표준 라이브러리만으로 읽습니다."""
    b = path.read_bytes()[:64 * 1024]
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP":
        if b[12:16] == b"VP8 ":
            w, h = struct.unpack("<HH", b[26:30]); return w & 0x3FFF, h & 0x3FFF
        if b[12:16] == b"VP8L":
            v = int.from_bytes(b[21:25], "little"); return (v & 0x3FFF) + 1, ((v >> 14) & 0x3FFF) + 1
        if b[12:16] == b"VP8X":
            return int.from_bytes(b[24:27], "little") + 1, int.from_bytes(b[27:30], "little") + 1
    if b[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", b[16:24])
    if b[:2] == b"\xff\xd8":
        i = 2
        while i < len(b):
            if b[i] != 0xFF: i += 1; continue
            m = b[i + 1]
            if m in (0xC0, 0xC1, 0xC2):
                h, w = struct.unpack(">HH", b[i + 5:i + 9]); return w, h
            i += 2 + struct.unpack(">H", b[i + 2:i + 4])[0]
    return None


def images_in(md):
    return re.findall(r'^!\[([^\]]*)\]\(([^)\s]+)', md, re.M)


def img_url(name): return "/images/" + urllib.parse.quote(name)


# ---------- markdown -> html ----------
URLS = {}  # slug -> url


def link(href):
    if href.startswith("/"):
        slug = href.split("#")[0].strip("/").split("/")[-1]
        href = URLS.get(slug, href)
        return urllib.parse.quote(href, safe="/#-")
    return esc(href, quote=True)


def inline(s):
    s = esc(s, quote=False).replace("{{phone}}", SITE["phone"])
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: f'<a href="{link(m.group(2))}">{m.group(1)}</a>', s)


def tel_button():
    p = SITE["phone"]
    return f'<p><a class="call-btn" href="tel:{p.replace("-", "")}">{p} 전화 문의</a></p>'


def to_html(md):
    out, para, items, ordered, n_img = [], [], [], False, 0

    def flush():
        nonlocal para, items
        if para:
            out.append(f"<p>{inline(' '.join(para))}</p>"); para = []
        if items:
            tag = "ol" if ordered else "ul"
            out.append(f"<{tag}>" + "".join(f"<li>{inline(i)}</li>" for i in items) + f"</{tag}>"); items = []

    for raw in md.splitlines():
        line = raw.strip()
        if not line:
            flush(); continue
        m = re.match(r'^!\[([^\]]*)\]\(([^)\s]+)(?:\s+"([^"]*)")?\)$', line)
        if m:
            flush()
            alt, name, cap = m.group(1), m.group(2), m.group(3)
            size = image_size(ROOT / "images" / name) or (1200, 800)
            load_attr = 'fetchpriority="high"' if n_img == 0 else 'loading="lazy" decoding="async"'
            small = Path(name).stem + "-640.webp"  # 작은 화면용 사본이 있으면 srcset 으로 함께 제공
            srcset = (f' srcset="{img_url(small)} 640w, {img_url(name)} {size[0]}w" sizes="(max-width: 900px) 92vw, 760px"'
                      if (ROOT / "images" / small).exists() else "")
            fig = f'<img src="{img_url(name)}"{srcset} alt="{esc(alt)}" width="{size[0]}" height="{size[1]}" {load_attr}>'
            out.append(f"<figure>{fig}" + (f"<figcaption>{inline(cap)}</figcaption>" if cap else "") + "</figure>")
            n_img += 1; continue
        if line == "::tel::":
            flush(); out.append(tel_button()); continue
        if line.startswith("::"):
            flush(); continue  # 정적 사이트에서 쓰지 않는 지시어(예: 단축코드)는 건너뜀
        m = re.match(r"^(#{1,4})\s+(.*)$", line)
        if m:
            flush(); lv = max(2, len(m.group(1)))  # 본문 H1 은 H2 로 (제목이 H1)
            out.append(f"<h{lv}>{inline(m.group(2))}</h{lv}>"); continue
        m = re.match(r"^(-|\d+\.)\s+(.*)$", line)
        if m:
            if para: flush()
            is_ol = m.group(1) != "-"
            if items and is_ol != ordered: flush()
            ordered = is_ol; items.append(m.group(2)); continue
        if items: flush()
        para.append(line)
    flush()
    return "\n".join(out)


def plain_text(md):
    """본문 글자 수(공백 포함, 마크업·링크 주소 제외)."""
    t = re.sub(r"^(::|!\[).*$", "", md, flags=re.M)
    t = re.sub(r"\]\([^)]*\)", "", t)
    t = re.sub(r"^(#{1,4}|-|\d+\.)\s+", "", t, flags=re.M)
    t = t.replace("**", "").replace("[", "")
    return re.sub(r"\s+", " ", t).strip()


# ---------- SEO 점검 ----------
def menu_items():
    out = []
    for it in SITE["menu"]["items"]:
        out.append({**it, "parent": None})
        out += [{**ch, "parent": it["page"]} for ch in it.get("children", [])]
    return out


def check(docs):
    seo, errors, warns = SITE["seo"], [], []
    slugs = {d["slug"] for d in docs}
    cats = {c["name"] for c in SITE["categories"]}
    for d in docs:
        f, kw, desc = d["file"], d.get("focus_keyword", ""), d.get("meta_description", "")
        if not d.get("title"): errors.append(f"{f}: title 없음")
        if d.get("parent") and d["parent"] not in slugs: errors.append(f"{f}: 부모 페이지 '{d['parent']}' 없음")
        for c in as_list(d.get("categories")):
            if c not in cats: errors.append(f"{f}: site.json에 없는 카테고리 '{c}'")
        for href in re.findall(r"\]\((/[^)]+)\)", d["body"]):
            s = href.split("#")[0].strip("/").split("/")[-1]
            if s and s not in slugs: errors.append(f"{f}: 내부 링크 대상 없음 {href}")
        imgs = images_in(d["body"])
        for alt, name in imgs:
            if not (ROOT / "images" / name).exists(): errors.append(f"{f}: 이미지 파일 없음 images/{name}")
            if not alt.strip(): errors.append(f"{f}: 이미지 alt 없음 {name}")
        if d.get("skip_seo") == "true" or d["slug"] == SITE["blog"]:
            continue
        if not kw: errors.append(f"{f}: focus_keyword 없음")
        if not (seo["meta_min"] <= len(desc) <= seo["meta_max"]):
            warns.append(f"{f}: meta_description {len(desc)}자 (권장 {seo['meta_min']}~{seo['meta_max']}자)")
        k = kw.replace(" ", "")
        if k and k not in desc.replace(" ", ""): warns.append(f"{f}: meta_description에 키워드 '{kw}' 없음")
        first = next((l for l in d["body"].splitlines() if l.strip() and not l.startswith(("#", "::", "!["))), "")
        if k and k not in first.replace(" ", ""): warns.append(f"{f}: 첫 문단에 키워드 '{kw}' 없음")
        n = len(plain_text(d["body"]))
        need = seo["min_chars_page" if d["type"] == "page" else "min_chars_post"]
        if n < need: warns.append(f"{f}: 본문 {n}자(공백 포함) (권장 {need}자 이상)")
        if re.findall(r"^# ", d["body"], re.M): warns.append(f"{f}: 본문 H1(#) — 제목이 H1이므로 ## 부터 쓰세요")
        if imgs and k and not any(k in a.replace(" ", "") for a, _ in imgs):
            warns.append(f"{f}: 이미지 alt 중 키워드 '{kw}'가 들어간 것이 없음")
    for item in menu_items():
        if item["page"] not in slugs: errors.append(f"site.json 메뉴: 페이지 '{item['page']}' 없음")
    if not (ROOT / SITE["og_image"].lstrip("/")).exists():
        errors.append(f"site.json og_image 파일 없음: {SITE['og_image']} (python3 scripts/make_images.py 로 생성)")
    for w in warns: print("경고:", w)
    for e in errors: print("오류:", e)
    print(f"점검 완료: 문서 {len(docs)}개, 오류 {len(errors)}개, 경고 {len(warns)}개")
    return not errors


# ---------- layout ----------
def hero_svg():
    wins = "".join(f'<use href="#w" x="{(i*83)%1190}" y="{100+(i*47)%190}" opacity="{.3+(i%5)/7:.2f}"/>' for i in range(140))
    bld = "".join(f'<rect x="{x}" y="{y}" width="{w}" height="{420-y}"/>' for x, y, w in
                  [(0,170,90),(95,120,70),(170,200,110),(290,90,80),(380,150,120),(510,60,70),(590,180,140),(740,110,90),(840,160,120),(970,80,80),(1060,190,140)])
    return f'''<svg viewBox="0 0 1200 420" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><defs>
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#090505"/><stop offset=".7" stop-color="#2a0d0b"/><stop offset="1" stop-color="#6e1f1a"/></linearGradient>
<linearGradient id="bar" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3d1512"/><stop offset="1" stop-color="#120707"/></linearGradient>
<radialGradient id="lamp" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#f5c56b" stop-opacity=".55"/><stop offset="1" stop-color="#f5c56b" stop-opacity="0"/></radialGradient>
<rect id="w" width="7" height="9" rx="1" fill="#f5c56b"/>
<g id="glass"><path d="M0 0h44l-6 46c-1 8-7 12-16 12s-15-4-16-12z" fill="#efe6e3" fill-opacity=".14" stroke="#efe6e3" stroke-opacity=".55" stroke-width="2"/><path d="M5 22h34l-3 22c-1 6-6 9-14 9s-13-3-14-9z" fill="#dc4a3f" fill-opacity=".8"/><rect x="19" y="58" width="6" height="34" fill="#efe6e3" fill-opacity=".5"/><ellipse cx="22" cy="94" rx="20" ry="5" fill="#efe6e3" fill-opacity=".45"/></g></defs>
<rect width="1200" height="420" fill="url(#sky)"/><g fill="#140909">{bld}</g><g class="win">{wins}</g>
<rect y="300" width="1200" height="120" fill="url(#bar)"/><rect y="296" width="1200" height="8" fill="#dc4a3f" fill-opacity=".45"/>
<circle cx="860" cy="160" r="220" fill="url(#lamp)"/><use href="#glass" x="820" y="200"/><use href="#glass" x="900" y="206"/>
<ellipse cx="880" cy="302" rx="120" ry="10" fill="#000" fill-opacity=".35"/></svg>'''


def u(path):  # 경로를 링크용으로 인코딩
    return urllib.parse.quote(path, safe="/#-")


def layout(*, title, desc, path, body, active=None, hero="", og_image=None, og_type="website", jsonld=None, noindex=False, ctx):
    canonical = BASE + u(path)
    og_img = BASE + u(og_image or SITE["og_image"])
    nav = []
    for it in SITE["menu"]["items"]:
        url = URLS[it["page"]]
        cur = ' aria-current="page"' if active == it["page"] else ""
        a = f'<a href="{u(url)}"{cur}>{esc(it["label"])}</a>'
        if it.get("children"):
            subs = "".join(f'<a href="{u(URLS[c["page"]])}">{esc(c["label"])}</a>' for c in it["children"])
            a = f'<div class="dd">{a}<div class="sub">{subs}</div></div>'
        nav.append(a)
    foot = "".join(f'<a href="{u(URLS[it["page"]])}">{esc(it["label"])}</a>' for it in SITE["menu"]["items"])
    ld = "".join('<script type="application/ld+json">' + json.dumps(x, ensure_ascii=False).replace("</", "<\\/") + "</script>" for x in (jsonld or []))
    return f'''<!DOCTYPE html>
<html lang="{SITE['language']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{canonical}">
{'<meta name="robots" content="noindex">' if noindex else ''}
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="{esc(SITE['title'])}">
<meta property="og:locale" content="ko_KR">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{og_img}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#0c0707">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Gowun+Batang:wght@700&family=Noto+Sans+KR:wght@400;700&display=swap">
<link rel="stylesheet" href="/style.css?v={ctx['css_v']}">
<link rel="sitemap" type="application/xml" href="/sitemap.xml">
{ld}
</head>
<body>
<a class="skip" href="#content">본문 바로가기</a>
<header><div class="bar"><a class="logo" href="/">{esc(SITE['title'])}<small>{esc(SITE['tagline'])}</small></a><nav class="main" aria-label="주 메뉴">{''.join(nav)}</nav></div></header>
{hero}
<div class="wrap"><main id="content">{body}</main>{ctx['aside']}</div>
<footer><div class="bar"><span>© {datetime.date.today().year} {esc(SITE['title'])} · 전화 <a href="tel:{SITE['phone'].replace('-', '')}">{SITE['phone']}</a></span><nav aria-label="하단 메뉴">{foot}</nav></div></footer>
</body>
</html>
'''


def aside(docs, posts):
    cats = [(c, [p for p in posts if c["name"] in as_list(p.get("categories"))]) for c in SITE["categories"]]
    subs = [d for d in docs if d.get("parent")]
    li = lambda d: f'<li><a href="{u(d["url"])}">{esc(d["title"])}</a></li>'
    return f'''<aside>
<section class="call"><h2>예약 및 문의</h2><b><a href="tel:{SITE['phone'].replace('-', '')}" style="color:inherit;text-decoration:none">{SITE['phone']}</a></b><p>365일 상담 가능</p></section>
{f'<section><h2>강서 지역 안내</h2><ul>{"".join(li(d) for d in subs)}</ul></section>' if subs else ''}
<section><h2>최근 글</h2><ul>{"".join(li(d) for d in posts[:6])}</ul></section>
<section><h2>카테고리</h2><ul>{"".join(f'<li><a href="{u(cat_url(c))}">{esc(c["name"])} ({len(ps)})</a></li>' for c, ps in cats if ps)}</ul></section>
</aside>'''


def cat_url(c): return f"/category/{c['slug']}/"


def card(d):
    chips = "".join(f'<span class="chip">{esc(c)}</span>' for c in as_list(d.get("categories")))
    return f'<a class="card" href="{u(d["url"])}">{chips}<h2>{esc(d["title"])}</h2><p>{esc(d.get("date", "")[:10])} · {esc(d.get("meta_description", ""))}</p></a>'


def page_title(d):
    t = d.get("seo_title") or d["title"]
    return t if SITE["title"] in t else f"{t} | {SITE['title']}"


def write(path, text):
    f = OUT / path.lstrip("/")
    if path.endswith("/"): f = f / "index.html"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding="utf-8")


# ---------- build ----------
def build(docs):
    if OUT.exists(): shutil.rmtree(OUT)
    OUT.mkdir()
    for d in docs: URLS[d["slug"]] = d["url"]
    pages = [d for d in docs if d["type"] == "page"]
    posts = sorted((d for d in docs if d["type"] == "post"), key=lambda d: d.get("date", ""), reverse=True)
    by_slug = {d["slug"]: d for d in docs}
    css = (ROOT / "theme" / "style.css").read_text(encoding="utf-8")
    css_min = re.sub(r"/\*.*?\*/|\n", "", css, flags=re.S)
    ctx = {"css_v": hashlib.sha1(css_min.encode()).hexdigest()[:8], "aside": aside(docs, posts)}
    (OUT / "style.css").write_text(css_min, encoding="utf-8")
    shutil.copytree(ROOT / "images", OUT / "images")
    site_ld = {"@context": "https://schema.org", "@type": "WebSite", "name": SITE["title"], "url": BASE + "/", "inLanguage": "ko-KR"}
    sitemap = []

    def menu_active(d):
        if d.get("parent"): return d["parent"] if d["parent"] != SITE["home"] else SITE["home"]
        if d["type"] == "post": return SITE["blog"]
        return d["slug"]

    for d in docs:
        if d["slug"] == SITE["blog"]:
            continue
        crumbs = [("홈", "/")]
        if d.get("parent"): crumbs.append((by_slug[d["parent"]]["title"], by_slug[d["parent"]]["url"]))
        if d["type"] == "post": crumbs.append(("blogs", URLS[SITE["blog"]]))
        crumbs.append((d["title"], d["url"]))
        crumb_html = "" if d["url"] == "/" else '<p class="crumb">' + " › ".join(
            f'<a href="{u(url)}">{esc(t)}</a>' for t, url in crumbs[:-1]) + f" › {esc(d['title'])}</p>"
        meta = ""
        if d["type"] == "post":
            meta = f'<p class="meta"><time datetime="{esc(d.get("date", "")[:10])}">{esc(d.get("date", "")[:10])}</time> · ' + ", ".join(
                f'<a href="{u(cat_url(c))}">{esc(c["name"])}</a>' for c in SITE["categories"] if c["name"] in as_list(d.get("categories"))) + "</p>"
        siblings = [x for x in pages if d.get("parent") and x.get("parent") == d["parent"]] or [x for x in pages if x.get("parent") == d["slug"]]
        subnav = ('<ul class="subnav" aria-label="지역 페이지">' + "".join(
            f'<li><a href="{u(x["url"])}"{" aria-current=page" if x is d else ""}>{esc(x["title"])}</a></li>' for x in siblings) + "</ul>") if siblings else ""
        tags = as_list(d.get("tags"))
        tags_html = ('<ul class="tags">' + "".join(f"<li>#{esc(t)}</li>" for t in tags) + "</ul>") if tags else ""
        body = f'{crumb_html}<h1>{esc(d["title"])}</h1>{meta}<article>{to_html(d["body"])}</article>{tags_html}{subnav}'
        imgs = images_in(d["body"])
        og_image = img_url(imgs[0][1]) if imgs else None
        ld = [site_ld] if d["url"] == "/" else []
        if len(crumbs) > 1 and d["url"] != "/":
            ld.append({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": i, "name": t, "item": BASE + u(url)} for i, (t, url) in enumerate(crumbs, 1)]})
        if d["type"] == "post":
            ld.append({"@context": "https://schema.org", "@type": "BlogPosting", "headline": d["title"], "description": d.get("meta_description", ""),
                       "datePublished": d.get("date", "")[:10], "mainEntityOfPage": BASE + u(d["url"]), "inLanguage": "ko-KR",
                       **({"image": BASE + og_image} if og_image else {}), "author": {"@type": "Organization", "name": SITE["title"]}})
        hero = ""
        if d["url"] == "/":
            hero = f'<div class="hero"><img src="/images/home-hero.webp" srcset="/images/home-hero-640.webp 640w, /images/home-hero.webp 1152w" sizes="100vw" width="1152" height="864" alt="붉은 벨벳 소파와 대리석 테이블이 놓인 룸" fetchpriority="high" decoding="async"><div class="cap"><p>{esc(SITE["title"])}</p><span>{esc(SITE["tagline"])}</span></div></div>'
        write(d["url"], layout(title=page_title(d), desc=d.get("meta_description", ""), path=d["url"], body=body,
                               active=menu_active(d), hero=hero, og_image=og_image, og_type="article" if d["type"] == "post" else "website",
                               jsonld=ld, ctx=ctx))
        sitemap.append((d["url"], d.get("date", "")[:10] or datetime.date.fromtimestamp(d["mtime"]).isoformat()))

    blog = by_slug.get(SITE["blog"])
    if blog:
        body = f'<h1>{esc(blog["title"])}</h1><p class="meta">전체 글 {len(posts)}개 · 최신순</p><div class="cards">{"".join(card(p) for p in posts)}</div>'
        write(blog["url"], layout(title=f"{blog['title']} | {SITE['title']}", desc=f"{SITE['title']} 블로그 — 강남·강서 룸 이용 안내, 숙취해소, 호텔 추천 글 모음.",
                                  path=blog["url"], body=body, active=SITE["blog"], ctx=ctx))
        sitemap.append((blog["url"], posts[0].get("date", "")[:10] if posts else ""))
    for c in SITE["categories"]:
        ps = [p for p in posts if c["name"] in as_list(p.get("categories"))]
        if not ps: continue
        body = f'<p class="crumb"><a href="/">홈</a> › <a href="{u(URLS[SITE["blog"]])}">blogs</a> › {esc(c["name"])}</p><h1>카테고리: {esc(c["name"])}</h1><p class="meta">글 {len(ps)}개</p><div class="cards">{"".join(card(p) for p in ps)}</div>'
        write(cat_url(c), layout(title=f"{c['name']} | {SITE['title']}", desc=f"{SITE['title']} 블로그의 '{c['name']}' 카테고리 글 {len(ps)}개를 모았습니다.",
                                 path=cat_url(c), body=body, active=SITE["blog"], ctx=ctx))
        sitemap.append((cat_url(c), ps[0].get("date", "")[:10]))

    # 404
    (OUT / "404.html").write_text(layout(title=f"페이지를 찾을 수 없습니다 | {SITE['title']}", desc="요청하신 페이지를 찾을 수 없습니다.", path="/404.html",
                                         body='<h1>페이지를 찾을 수 없습니다</h1><p>주소가 바뀌었거나 삭제된 페이지입니다.</p><p><a class="call-btn" href="/">홈으로 가기</a></p>',
                                         noindex=True, ctx=ctx), encoding="utf-8")
    # sitemap / robots
    sm = "".join(f"<url><loc>{BASE}{u(p)}</loc>{f'<lastmod>{m}</lastmod>' if m else ''}</url>" for p, m in sitemap)
    (OUT / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>\n', encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n", encoding="utf-8")
    # favicon
    (OUT / "favicon.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#0c0707"/><path d="M18 14h28l-4 22c-1 6-5 9-10 9s-9-3-10-9z" fill="#dc4a3f"/><rect x="30" y="44" width="4" height="10" fill="#efe6e3"/><rect x="22" y="53" width="20" height="3" rx="1.5" fill="#efe6e3"/></svg>', encoding="utf-8")
    # Cloudflare Pages: 캐시·보안 헤더, 예전 주소 리다이렉트
    (OUT / "_headers").write_text("""/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  X-Frame-Options: SAMEORIGIN
  Permissions-Policy: camera=(), microphone=(), geolocation=()

/images/*
  Cache-Control: public, max-age=31536000, immutable

/style.css
  Cache-Control: public, max-age=31536000, immutable

/favicon.svg
  Cache-Control: public, max-age=604800
""", encoding="utf-8")
    redirects = [(u(f"/{SITE['home']}/"), "/", 301)]
    for line in (ROOT / "redirects.txt").read_text(encoding="utf-8").splitlines() if (ROOT / "redirects.txt").exists() else []:
        if line.strip() and not line.startswith("#"):
            a, b, *code = line.split()
            redirects.append((u(a), u(b), int(code[0]) if code else 301))
    (OUT / "_redirects").write_text("".join(f"{a} {b} {c}\n" for a, b, c in redirects), encoding="utf-8")
    files = list(OUT.rglob("*"))
    print(f"생성: public/ (HTML {sum(1 for f in files if f.suffix == '.html')}개, 이미지 {sum(1 for f in files if f.parent.name == 'images')}개, "
          f"{sum(f.stat().st_size for f in files if f.is_file())/1024:.0f} KB)")


def main():
    docs = load()
    ok = check(docs)
    if "--check" in sys.argv:
        sys.exit(0 if ok else 1)
    if not ok:
        sys.exit("오류를 고친 뒤 다시 실행하세요.")
    build(docs)


if __name__ == "__main__":
    main()
