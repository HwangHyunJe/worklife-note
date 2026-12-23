# 직장인 생활노트

Cloudflare Pages / GitHub Pages 호스팅 0원 정적 블로그입니다.

## 글 추가 방법
1. `posts/YYYY-MM-DD-제목.md` 파일을 추가합니다.
2. `python3 build.py`를 실행하면 `articles/`, `index.html`, `sitemap.xml`, `robots.txt`가 자동 갱신됩니다.
3. GitHub 저장소에 push하면 Cloudflare Pages가 자동으로 배포합니다.

## Cloudflare Pages 연결 설정
- Framework preset: `None`
- Build command: (비워 둠 — 빌드된 HTML이 이미 커밋되어 있음)
- Build output directory: `/`
