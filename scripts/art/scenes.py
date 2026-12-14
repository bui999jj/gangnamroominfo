"""지역별 일러스트(SVG) 생성기. scripts/make_images.py 가 사용합니다.
모든 그림은 코드로 그린 일러스트이며 실제 업소 사진이 아닙니다."""
import random

W, H = 1200, 800

AREAS = {
    # slug: (기본 색상(hue), 랜드마크 종류)
    "가양룸사롱": (205, "bridge"),
    "화곡룸사롱": (330, "hill"),
    "등촌룸사롱": (265, "towers"),
    "방화룸사롱": (190, "plane"),
    "염창룸사롱": (170, "salt"),
    "발산룸사롱": (140, "dome"),
}


def hsl(h, s, l, a=1):
    return f"hsla({h % 360},{s}%,{l}%,{a})"


def defs(h):
    return f"""<defs>
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{hsl(h+20,45,7)}"/><stop offset=".65" stop-color="{hsl(h,45,18)}"/><stop offset="1" stop-color="{hsl(h-25,55,30)}"/></linearGradient>
<linearGradient id="floor" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{hsl(h,30,14)}"/><stop offset="1" stop-color="{hsl(h,30,6)}"/></linearGradient>
<linearGradient id="water" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{hsl(h,50,20)}"/><stop offset="1" stop-color="{hsl(h,50,8)}"/></linearGradient>
<radialGradient id="glow" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#ffd9b0" stop-opacity=".7"/><stop offset="1" stop-color="#ffd9b0" stop-opacity="0"/></radialGradient>
<radialGradient id="glowc" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="{hsl(h+150,90,70)}" stop-opacity=".6"/><stop offset="1" stop-color="{hsl(h+150,90,70)}" stop-opacity="0"/></radialGradient>
<filter id="blur"><feGaussianBlur stdDeviation="6"/></filter>
</defs>"""


def stars(r, n=60):
    return "".join(f'<circle cx="{r.randint(0,W)}" cy="{r.randint(0,320)}" r="{r.choice([1,1,1.5,2])}" fill="#fff" opacity="{r.uniform(.3,.9):.2f}"/>' for _ in range(n))


def skyline(r, h, base, height, dark=10, win=True):
    out, x = [], -20
    while x < W:
        bw, bh = r.randint(50, 130), r.randint(int(height * .4), height)
        out.append(f'<rect x="{x}" y="{base-bh}" width="{bw}" height="{bh+2}" fill="{hsl(h,30,dark)}"/>')
        if win:
            for wy in range(base - bh + 14, base - 10, 22):
                for wx in range(x + 10, x + bw - 12, 18):
                    if r.random() < .35:
                        out.append(f'<rect x="{wx}" y="{wy}" width="8" height="11" rx="1" fill="#ffd9a8" opacity="{r.uniform(.4,1):.2f}"/>')
        x += bw + r.randint(4, 14)
    return "".join(out)


def landmark(kind, h, r):
    if kind == "bridge":  # 한강 다리와 강물
        arches = "".join(f'<path d="M{x} 520 Q{x+100} 420 {x+200} 520" fill="none" stroke="{hsl(h,40,70)}" stroke-width="6"/>' for x in range(0, W, 200))
        lights = "".join(f'<circle cx="{x}" cy="516" r="4" fill="#ffe0b0"/><rect x="{x-2}" y="520" width="4" height="200" fill="#ffe0b0" opacity=".12"/>' for x in range(20, W, 40))
        return f'<rect y="520" width="{W}" height="280" fill="url(#water)"/><rect y="514" width="{W}" height="10" fill="{hsl(h,30,25)}"/>{arches}{lights}'
    if kind == "hill":  # 우장산 능선과 빼곡한 주택가
        houses = "".join(f'<rect x="{x}" y="{560-r.randint(30,90)}" width="{r.randint(40,70)}" height="200" fill="{hsl(h,25,r.randint(9,14))}"/><rect x="{x+12}" y="{560-r.randint(10,40)}" width="9" height="10" fill="#ffd9a8" opacity=".8"/>' for x in range(-10, W, 52))
        return f'<path d="M0 470 Q250 330 520 420 T1200 400 V800 H0Z" fill="{hsl(h-40,30,12)}"/>{houses}<rect y="600" width="{W}" height="200" fill="url(#floor)"/>'
    if kind == "towers":  # 아파트 단지
        t = ""
        for i, x in enumerate(range(60, W, 190)):
            hh = 330 + (i % 3) * 50
            t += f'<rect x="{x}" y="{620-hh}" width="120" height="{hh}" fill="{hsl(h,25,13)}"/>'
            for wy in range(620 - hh + 18, 600, 26):
                for wx in (x + 14, x + 44, x + 74, x + 98):
                    if r.random() < .5:
                        t += f'<rect x="{wx}" y="{wy}" width="12" height="12" fill="#ffd9a8" opacity="{r.uniform(.4,1):.2f}"/>'
        return t + f'<rect y="620" width="{W}" height="180" fill="url(#floor)"/>'
    if kind == "plane":  # 개화산과 착륙하는 비행기
        return (f'<path d="M0 520 Q300 380 600 470 T1200 500 V800 H0Z" fill="{hsl(h-30,30,11)}"/>'
                f'<g transform="translate(760 170) rotate(-8)"><rect x="0" y="-9" width="190" height="18" rx="9" fill="#e8eef5"/><path d="M80 0 L40 -70 H62 L120 0Z" fill="#cdd6e0"/><path d="M80 0 L40 70 H62 L120 0Z" fill="#cdd6e0"/><path d="M0 -4 L-20 -40 H-6 L20 -4Z" fill="#cdd6e0"/>'
                f'<circle cx="-4" cy="0" r="5" fill="#ff5c6c"/><circle cx="190" cy="0" r="40" fill="url(#glow)"/></g>'
                f'<rect y="610" width="{W}" height="190" fill="url(#floor)"/>'
                + "".join(f'<rect x="{x}" y="640" width="40" height="5" fill="#ffe08a" opacity=".7"/>' for x in range(0, W, 90)))
    if kind == "salt":  # 소금 창고 기와지붕과 강
        return (f'<rect y="560" width="{W}" height="240" fill="url(#water)"/>'
                f'<g transform="translate(220 380)"><path d="M-40 70 Q150 10 340 70 L310 90 H-10Z" fill="{hsl(h,20,20)}"/><rect x="10" y="90" width="280" height="90" fill="{hsl(h,15,82)}"/>'
                + "".join(f'<rect x="{x}" y="105" width="8" height="75" fill="{hsl(h,30,25)}"/>' for x in range(30, 290, 40))
                + f'<rect y="180" x="-20" width="340" height="14" fill="{hsl(h,20,30)}"/></g>'
                + "".join(f'<path d="M{x} {600+i*30} h60" stroke="#ffd9a8" stroke-opacity=".35" stroke-width="3"/>' for i in range(5) for x in range(r.randint(0, 80), W, 160)))
    if kind == "dome":  # 유리 온실 돔과 공원
        ribs = "".join(f'<path d="M{600+dx} 560 Q600 {300} {600-dx} 560" fill="none" stroke="{hsl(h,40,75)}" stroke-opacity=".55" stroke-width="3"/>' for dx in range(40, 300, 40))
        trees = "".join(f'<circle cx="{x}" cy="{560-r.randint(0,30)}" r="{r.randint(28,48)}" fill="{hsl(h,35,r.randint(12,18))}"/>' for x in range(-20, W, 70) if abs(x - 600) > 260)
        return (f'<path d="M300 560 Q600 260 900 560Z" fill="{hsl(h,40,30)}" fill-opacity=".45"/>{ribs}'
                f'<ellipse cx="600" cy="470" rx="200" ry="90" fill="url(#glow)" opacity=".5"/>{trees}<rect y="560" width="{W}" height="240" fill="url(#floor)"/>')
    return ""


def scene_town(slug, h, kind, r):
    return f'<rect width="{W}" height="{H}" fill="url(#sky)"/>{stars(r)}<circle cx="{r.randint(150,1050)}" cy="120" r="34" fill="#fff4dc" opacity=".9"/>{skyline(r,h,560,330,9)}{landmark(kind,h,r)}'


def scene_street(slug, h, kind, r):
    signs = ""
    for i, x in enumerate(range(60, W, 230)):
        c = hsl(h + 150 + i * 35, 85, 65)
        signs += (f'<rect x="{x}" y="{200+(i%2)*60}" width="34" height="{180+(i%3)*30}" rx="6" fill="none" stroke="{c}" stroke-width="4"/>'
                  f'<rect x="{x-10}" y="{190+(i%2)*60}" width="54" height="{200+(i%3)*30}" fill="{c}" opacity=".12" filter="url(#blur)"/>')
    lamps = "".join(f'<rect x="{x}" y="330" width="6" height="320" fill="{hsl(h,15,25)}"/><circle cx="{x+3}" cy="328" r="70" fill="url(#glow)"/><circle cx="{x+3}" cy="328" r="9" fill="#ffe6c2"/>' for x in (180, 600, 1020))
    road = (f'<path d="M0 650 L{W} 650 V800 H0Z" fill="{hsl(h,20,9)}"/>'
            + "".join(f'<rect x="{x}" y="720" width="70" height="8" fill="#f6efe2" opacity=".5"/>' for x in range(20, W, 140))
            + "".join(f'<rect x="{x}" y="652" width="{r.randint(30,90)}" height="148" fill="{hsl(h+150,80,60)}" opacity=".07"/>' for x in range(60, W, 230)))
    people = "".join(f'<g transform="translate({x} 570)" fill="{hsl(h,25,5)}"><circle cy="-62" r="13"/><rect x="-14" y="-48" width="28" height="60" rx="12"/><rect x="-12" y="8" width="10" height="72"/><rect x="2" y="8" width="10" height="72"/></g>' for x in r.sample(range(120, 1100, 60), 4))
    return f'<rect width="{W}" height="{H}" fill="url(#sky)"/>{skyline(r,h,650,520,12)}{signs}{lamps}{road}{people}'


def scene_room(slug, h, kind, r):
    wall = hsl(h, 35, 13)
    return (f'<rect width="{W}" height="{H}" fill="{wall}"/>'
            + "".join(f'<rect x="{x}" y="0" width="2" height="560" fill="{hsl(h,30,20)}"/>' for x in range(0, W, 80))
            + f'<rect x="380" y="110" width="440" height="250" rx="10" fill="{hsl(h,40,6)}" stroke="{hsl(h,30,30)}" stroke-width="6"/>'
            f'<rect x="396" y="126" width="408" height="218" fill="{hsl(h+150,60,30)}" opacity=".55"/><path d="M420 300 Q520 200 600 260 T780 220" stroke="{hsl(h+150,90,75)}" stroke-width="5" fill="none" opacity=".8"/>'
            + "".join(f'<circle cx="{x}" cy="40" r="90" fill="url(#glowc)"/><circle cx="{x}" cy="40" r="10" fill="#fff"/>' for x in (200, 600, 1000))
            + f'<rect y="560" width="{W}" height="240" fill="url(#floor)"/>'
            f'<path d="M80 470 Q80 420 130 420 H1070 Q1120 420 1120 470 V640 H80Z" fill="{hsl(h,45,24)}"/>'
            f'<rect x="80" y="560" width="1040" height="80" rx="20" fill="{hsl(h,45,30)}"/>'
            + "".join(f'<path d="M{x} 430 v120" stroke="{hsl(h,45,18)}" stroke-width="3"/>' for x in range(200, 1100, 120))
            + f'<rect x="300" y="650" width="600" height="26" rx="8" fill="{hsl(h,10,70)}" opacity=".85"/><rect x="330" y="676" width="16" height="90" fill="{hsl(h,10,30)}"/><rect x="854" y="676" width="16" height="90" fill="{hsl(h,10,30)}"/>'
            f'<ellipse cx="600" cy="652" rx="280" ry="30" fill="url(#glow)" opacity=".5"/>')


def glass(x, y, h, s=1):
    return (f'<g transform="translate({x} {y}) scale({s})"><path d="M0 0h70l-10 80c-2 14-12 20-25 20s-23-6-25-20z" fill="#fff" fill-opacity=".1" stroke="#fff" stroke-opacity=".6" stroke-width="3"/>'
            f'<path d="M8 38h54l-6 40c-1 10-9 14-21 14s-20-4-21-14z" fill="{hsl(h+150,70,62)}" fill-opacity=".8"/><rect x="32" y="100" width="7" height="60" fill="#fff" fill-opacity=".55"/><ellipse cx="35" cy="162" rx="32" ry="7" fill="#fff" fill-opacity=".45"/></g>')


def scene_table(slug, h, kind, r):
    fruits = ""
    for _ in range(14):
        fx, fy = r.randint(420, 760), r.randint(470, 540)
        fruits += f'<circle cx="{fx}" cy="{fy}" r="{r.randint(16,26)}" fill="{r.choice(["#f2c14e","#e4572e","#9bc53d","#f7a1c4","#ffe066","#c3423f"])}"/>'
    return (f'<rect width="{W}" height="{H}" fill="{hsl(h,35,10)}"/><circle cx="600" cy="300" r="420" fill="url(#glow)" opacity=".45"/>'
            f'<rect y="560" width="{W}" height="240" fill="{hsl(h,25,22)}"/><rect y="556" width="{W}" height="8" fill="{hsl(h,30,40)}"/>'
            f'<ellipse cx="590" cy="560" rx="260" ry="50" fill="#f4f1ea"/><ellipse cx="590" cy="552" rx="230" ry="40" fill="#e9e4da"/>{fruits}'
            f'<g transform="translate(900 250)"><rect x="0" y="80" width="110" height="240" rx="18" fill="{hsl(h-20,50,18)}"/><rect x="38" y="0" width="34" height="90" rx="8" fill="{hsl(h-20,50,15)}"/><rect x="14" y="170" width="82" height="70" rx="6" fill="#f3e6c8"/><rect x="24" y="190" width="62" height="6" fill="{hsl(h,30,40)}"/><rect x="24" y="205" width="46" height="5" fill="{hsl(h,30,50)}"/></g>'
            + glass(180, 390, h, 1.2) + glass(300, 410, h, 1.05)
            + f'<ellipse cx="600" cy="790" rx="500" ry="40" fill="#000" opacity=".3"/>')


def scene_car(slug, h, kind, r):
    return (f'<rect width="{W}" height="{H}" fill="url(#sky)"/>{stars(r,40)}{skyline(r,h,520,260,10)}'
            f'<path d="M0 520 H{W} V800 H0Z" fill="{hsl(h,20,9)}"/>'
            + "".join(f'<rect x="{x}" y="650" width="90" height="10" fill="#f6efe2" opacity=".45"/>' for x in range(0, W, 180))
            + f'<path d="M850 600 L1200 520 V700Z" fill="#fff3d6" opacity=".18"/>'
            f'<g transform="translate(330 460)"><path d="M0 150 Q0 100 60 92 L150 40 Q190 20 260 20 H380 Q440 20 480 50 L560 96 Q620 104 620 150 V180 H0Z" fill="{hsl(h,15,12)}"/>'
            f'<path d="M170 56 Q195 40 250 40 H300 V96 H120Z" fill="{hsl(h,40,45)}" opacity=".55"/><path d="M320 40 H380 Q420 40 455 64 L500 96 H320Z" fill="{hsl(h,40,45)}" opacity=".55"/>'
            f'<rect x="0" y="120" width="620" height="6" fill="{hsl(h,20,40)}"/><circle cx="130" cy="185" r="48" fill="#0a0a0a"/><circle cx="130" cy="185" r="22" fill="#666"/><circle cx="490" cy="185" r="48" fill="#0a0a0a"/><circle cx="490" cy="185" r="22" fill="#666"/>'
            f'<rect x="590" y="120" width="30" height="16" rx="4" fill="#fff6dc"/><circle cx="610" cy="128" r="60" fill="url(#glow)"/><rect x="0" y="122" width="16" height="14" rx="3" fill="#ff4d5e"/></g>'
            f'<ellipse cx="640" cy="690" rx="340" ry="22" fill="#000" opacity=".45"/>')


SCENES = [scene_town, scene_street, scene_room, scene_table, scene_car]


def svg(slug, idx):
    h, kind = AREAS[slug]
    r = random.Random(f"{slug}-{idx}")
    body = SCENES[idx](slug, h, kind, r)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">{defs(h)}{body}</svg>'
