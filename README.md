# gangnamroominfo

강서룸싸롱 사이트를 **Cloudflare Pages** 에 올리기 위한 정적 사이트 저장소입니다.
글은 Markdown 으로 쓰고, `scripts/build.py` 가 페이지마다 HTML 을 만들어 `public/` 에 넣습니다.
서버·데이터베이스·WordPress 없이 동작합니다.

## 폴더 구조

```
site.json                 사이트 이름, 주소(base_url), 전화번호, 카테고리, 메뉴, SEO 기준
content/pages/*.md        페이지 (파일 1개 = 페이지 1개)
content/posts/*.md        블로그 글
images/                   본문 이미지(WebP)와 공유용 이미지(og-default.jpg)
theme/style.css           사이트 디자인
redirects.txt             예전 주소 → 새 주소 리다이렉트 목록
scripts/build.py          사이트 생성 + SEO 점검 (외부 패키지 없음)
wrangler.jsonc            Cloudflare Workers 배포 설정 (빌드 명령, public/ 폴더)
scripts/make_images.py    지역 일러스트 생성기 (Node + Playwright + Pillow 필요)
scripts/make_hero.py      홈 상단 사진·공유 이미지(og-default.jpg) 생성기 — 원본은 assets/home-hero.jpg
public/                   빌드 결과 (git 에 올리지 않음, Cloudflare 가 직접 빌드)
```

## Cloudflare 배포

### Workers 프로젝트로 연결한 경우 (지금 쓰는 방식)

저장소의 `wrangler.jsonc` 가 설정을 담고 있어서 대시보드에서 따로 고칠 것이 없습니다.
Deploy command `npx wrangler deploy` 가 실행되면 ① `python3 scripts/build.py` 로 `public/` 을 만들고
② `public/` 을 정적 자산으로 올립니다. `_headers`, `_redirects`, `404.html` 도 그대로 적용됩니다.

- `wrangler.jsonc` 의 `"name"` 은 Cloudflare 대시보드의 Worker 이름과 같아야 합니다.
- 도메인 연결: Worker → **Settings → Domains & Routes → Add → Custom domain**.

### Pages 프로젝트로 연결하는 경우

1. Cloudflare 대시보드 → **Workers & Pages** → **Create** → **Pages** → **Connect to Git**
2. 저장소 `bui999jj/gangnamroominfo` 선택, Production branch: `main`
3. 빌드 설정
   - Framework preset: **None**
   - Build command: `python3 scripts/build.py`
   - Build output directory: `public`
4. **Save and Deploy**. 이후 `main` 에 커밋할 때마다 자동으로 다시 배포됩니다.
5. 도메인 연결: 프로젝트 → **Custom domains** 에서 도메인을 추가합니다.
   도메인이 바뀌면 `site.json` 의 `base_url` 도 함께 바꾸세요(사이트맵·canonical·공유 링크에 쓰입니다).

## 만들어지는 것

- 페이지·글마다 `주소/index.html` (예: `/강서룸싸롱/가양룸사롱/`)
- 홈(`/`) = 강서룸싸롱 페이지. `/강서룸싸롱/` 은 홈으로 301 리다이렉트
- `/blogs/` 글 목록, `/category/<이름>/` 카테고리별 목록
- `sitemap.xml`, `robots.txt`, `404.html`, `favicon.svg`
- `_headers` (이미지·CSS 1년 캐시, 보안 헤더), `_redirects` (redirects.txt 내용)
- 각 페이지의 title, meta description, canonical, Open Graph, 구조화 데이터(JSON-LD: 사이트, 경로, 블로그 글)

## 글 쓰는 법

```markdown
---
title: 글 제목
slug: 주소에-쓰일-슬러그
parent: 강서룸싸롱                 # 하위 페이지일 때 (선택)
date: 2024-01-10 12:00:00          # 블로그 글만
categories: [호텔추천]               # 블로그 글만, site.json 에 있는 이름
tags: [태그1, 태그2]                 # 블로그 글만
focus_keyword: 핵심키워드
seo_title: 검색 결과에 보일 제목       # 선택 (없으면 title 사용)
meta_description: 검색 결과 설명 (70~160자)
---
첫 문단에는 핵심 키워드를 넣어 주세요.

## 소제목 (H2)
### 작은 소제목 (H3)

- 목록
1. 번호 목록

**굵게**, [다른 글 링크](/슬러그/)

![이미지 설명(alt)](파일명.webp "이미지 아래 캡션")

::tel::        ← 전화 문의 버튼 (번호는 site.json 의 phone)
```

- 이미지는 `images/` 에 넣고 파일명만 씁니다. 페이지의 첫 이미지가 공유(OG) 이미지가 됩니다.
- 하위 페이지 링크는 `/부모슬러그/하위슬러그/` 로 씁니다. 메뉴 하위 항목은 `site.json` 의 `menu.items[].children`.
- 본문에서 `{{phone}}` 은 site.json 전화번호로 바뀝니다.

## 로컬에서 확인

```bash
python3 scripts/build.py           # 점검 + public/ 생성
python3 scripts/build.py --check   # 점검만
python3 -m http.server -d public 8000   # http://localhost:8000 에서 보기
```

Cloudflare 와 똑같이 리다이렉트·헤더까지 보려면 `npx wrangler pages dev public` 을 쓰세요.

점검 항목: 제목·키워드 누락, 메타 설명 길이와 키워드, 첫 문단 키워드, 본문 글자 수(공백 포함 1800자 이상 권장),
본문 H1, 없는 카테고리·부모 페이지, 깨진 내부 링크, 이미지 파일·alt, 메뉴 대상 페이지, 공유 이미지.
GitHub Actions 도 커밋마다 같은 점검과 링크 확인을 합니다.

## 이미지

강서 지역 하위 페이지의 이미지는 코드로 그린 일러스트입니다(실제 매장 사진 아님). 가양·화곡·등촌·방화·발산룸사롱은 실제 사진을 씁니다: 원본은 `assets/<페이지>/`(위치 정보 등 메타데이터 제거)이고, `scripts/make_images.py` 는 이 페이지를 건너뜁니다.
새 사진은 `python3 scripts/optimize_photo.py 원본.jpg 방화룸사롱-이름` 으로 최적화합니다(메타데이터 제거, 큰 사본 + 휴대폰용 640px 사본 자동 생성). 파일명은 페이지 키워드로 시작하게 짓습니다(예: `가양룸사롱-가양역-1번출구.webp`).
