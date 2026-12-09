# gangnamroominfo

강서룸싸롱 WordPress 사이트의 페이지와 포스트를 Markdown 파일로 관리하고,
WordPress 가져오기 파일(`dist/wordpress-import.xml`)을 자동으로 만드는 저장소입니다.

## 폴더 구조

```
site.json                 사이트 제목, 전화번호, 카테고리, 메뉴, SEO 기준
content/pages/*.md        페이지 (파일 1개 = 페이지 1개)
content/posts/*.md        포스트 (파일 1개 = 포스트 1개)
scripts/build.py          Markdown → WordPress XML 변환 + SEO 점검
scripts/preview.py        사이트 미리보기 HTML 생성
dist/wordpress-import.xml 생성된 가져오기 파일 (직접 수정하지 마세요)
dist/preview.html         생성된 미리보기 (브라우저로 열기)
.github/workflows/        커밋할 때마다 자동 점검·빌드
```

## 글 쓰는 법

파일 맨 위에 정보(front matter)를 쓰고, 그 아래에 본문을 씁니다.

```markdown
---
title: 글 제목
slug: 주소에-쓰일-슬러그
date: 2024-01-10 12:00:00          # 포스트만
categories: [호텔추천]               # 포스트만, site.json 에 있는 이름
tags: [태그1, 태그2]                 # 포스트만
focus_keyword: 핵심키워드             # Yoast 포커스 키워드
seo_title: 검색 결과에 보일 제목       # Yoast SEO 제목 (선택)
meta_description: 검색 결과 설명 (70~160자)
---
첫 문단에는 핵심 키워드를 넣어 주세요.

## 소제목 (H2)
### 작은 소제목 (H3)
#### 더 작은 소제목 (H4)

- 목록
1. 번호 목록

**굵게**, [다른 글 링크](/슬러그/)

::tel::                       ← 전화 문의 버튼 (번호는 site.json 의 phone)
::shortcode [contact-form-7 id="123"]::
```

- 본문에서 `{{phone}}` 이라고 쓰면 site.json 의 전화번호로 바뀝니다. 번호가 바뀌면 site.json 한 곳만 고치면 됩니다.
- 글 제목이 H1 이므로 본문은 `##` 부터 쓰세요.
- 내부 링크는 `/슬러그/` 형식으로 쓰면 빌드할 때 대상이 있는지 확인합니다.

## 빌드

Python 3.8 이상만 있으면 됩니다(추가 패키지 없음).

```bash
python3 scripts/build.py           # SEO 점검 후 dist/wordpress-import.xml 생성
python3 scripts/build.py --check   # 점검만
python3 scripts/preview.py         # dist/preview.html 생성 → 브라우저로 열기
```

미리보기는 메뉴·페이지·블로그 목록·카테고리·사이드바를 갖춘 한 장짜리 HTML 입니다.
글마다 "SEO 정보 보기"를 열면 SEO 제목, 메타 설명(글자 수), 포커스 키워드와 검색 결과 모양을 볼 수 있습니다.
실제 WordPress 테마의 모양과는 다를 수 있습니다.

점검 항목: 제목·키워드 누락, 메타 설명 길이와 키워드 포함, 첫 문단 키워드,
본문 글자 수(공백 포함 1800자 이상 권장), 본문 H1 중복, 없는 카테고리, 깨진 내부 링크, 메뉴 대상 페이지.

GitHub 에 올리면 Actions 가 같은 점검을 돌리고, 생성된 XML 을 아티팩트로 올립니다.
`content/` 를 고친 뒤 `dist/` 를 다시 빌드하지 않고 커밋하면 Actions 가 실패로 알려 줍니다.

## WordPress 에 가져오기

1. 관리자 → 도구 → 가져오기 → WordPress 에서 `dist/wordpress-import.xml` 을 올립니다.
2. 모든 글은 **임시글**로 들어갑니다. 검토 후 일괄 작업 → 편집 → 상태 "공개".
3. 설정 → 읽기: 홈페이지 "강서룸싸롱", 글 페이지 "blogs".
4. 설정 → 고유주소: "글 이름"(`/%postname%/`) 이어야 내부 링크가 맞습니다.
5. 외모 → 메뉴에서 "메인 메뉴"를 헤더 위치에 지정합니다.
6. 이미지는 포함되어 있지 않으니 미디어에 올린 뒤 대표 이미지로 지정하세요.

같은 사이트에 이미 같은 슬러그의 글이 있으면 새 글 주소 끝에 `-2` 가 붙습니다.
