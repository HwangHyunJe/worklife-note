import html
import os
import re
from pathlib import Path

SITE_TITLE = os.environ.get("SITE_TITLE", "직장인 생활노트")
SITE_DESC = os.environ.get("SITE_DESC", "헷갈리는 연말정산, 세금, 4대보험, 최저임금, 생활 행정을 공식 원문 기준으로 쉽게 정리합니다.")
SITE_URL = os.environ.get("SITE_URL", "https://worklife-note.sak11335.workers.dev").rstrip("/")
NAVER_SITE_VERIFICATION = os.environ.get(
    "NAVER_SITE_VERIFICATION",
    "1ca8b67daca3d30874d33822190ec23620c04668",
)

ROOT = Path(__file__).parent
POSTS_DIR = ROOT / "posts"
OUT_POSTS_DIR = ROOT / "articles"
OUT_POSTS_DIR.mkdir(exist_ok=True)


def infer_category(post: dict) -> str:
    text = f"{post['slug']} {post['title']} {' '.join(post['tags'])}"
    if "연말정산" in text or "부양가족" in text:
        return "연말정산"
    if "4대보험" in text or "국민연금" in text or "건강보험" in text or "최저임금" in text:
        return "4대보험·임금"
    if "월세" in text or "세액공제" in text or "세금" in text:
        return "세금·공제"
    return "생활 행정"


def parse_inline(text: str) -> str:
    escaped = html.escape(text)
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"`(.+?)`", r"<code>\1</code>", escaped)
    escaped = re.sub(r"\[(.+?)\]\((https?://[^\s)]+)\)", r'<a href="\2" target="_blank" rel="noopener">\1</a>', escaped)
    return escaped


def parse_post(md_text: str):
    lines = md_text.splitlines()
    title = ""
    meta = {"date": "", "slug": "", "summary": "", "tags": ""}
    body_lines = []
    for line in lines:
        if not title and line.startswith("# "):
            title = line[2:].strip()
            continue
        m = re.match(r"^<!--\s*(\w+):\s*(.*?)\s*-->$", line)
        if m and m.group(1) in meta:
            meta[m.group(1)] = m.group(2).strip()
            continue
        body_lines.append(line)

    tags = [t.strip() for t in meta["tags"].split(",") if t.strip()]
    post = {
        "title": title,
        "date": meta["date"],
        "slug": meta["slug"],
        "summary": meta["summary"],
        "tags": tags,
        "html": md_to_html(body_lines),
    }
    post["category"] = infer_category(post)
    return post


def md_to_html(lines):
    out = []
    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        if not line.strip():
            i += 1
            continue
        if line.startswith("## "):
            out.append(f"<h2>{parse_inline(line[3:].strip())}</h2>")
            i += 1
            continue
        if line.startswith("> "):
            out.append(f"<blockquote>{parse_inline(line[2:].strip())}</blockquote>")
            i += 1
            continue
        if line.startswith("|"):
            table_lines = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                table_lines.append(lines[i].strip())
                i += 1
            rows = [
                [c.strip() for c in row.strip("|").split("|")]
                for row in table_lines
            ]
            if len(rows) >= 2 and all(re.match(r"^:?-{2,}:?$", c) for c in rows[1]):
                headers = rows[0]
                data_rows = rows[2:]
            else:
                headers = rows[0]
                data_rows = rows[1:]
            t = ['<div class="table-wrap"><table><thead><tr>']
            t.extend(f"<th>{parse_inline(h)}</th>" for h in headers)
            t.append("</tr></thead><tbody>")
            for r in data_rows:
                t.append("<tr>" + "".join(f"<td>{parse_inline(c)}</td>" for c in r) + "</tr>")
            t.append("</tbody></table></div>")
            out.append("".join(t))
            continue
        if line.startswith("- "):
            items = []
            while i < len(lines) and lines[i].strip().startswith("- "):
                items.append(f"<li>{parse_inline(lines[i].strip()[2:].strip())}</li>")
                i += 1
            out.append("<ul>" + "".join(items) + "</ul>")
            continue
        para = [line.strip()]
        i += 1
        while i < len(lines) and lines[i].strip() and not lines[i].lstrip().startswith(("#", "-", "|", ">")):
            para.append(lines[i].strip())
            i += 1
        out.append(f"<p>{parse_inline(' '.join(para))}</p>")
    return "\n".join(out)


def page_shell(title: str, desc: str, body: str, rel_root: str = "", canonical: str = "") -> str:
    canon_tag = f'<link rel="canonical" href="{html.escape(canonical)}">' if canonical else ""
    naver_verify_tag = (
        f'<meta name="naver-site-verification" content="{html.escape(NAVER_SITE_VERIFICATION)}" />'
        if NAVER_SITE_VERIFICATION
        else ""
    )
    home_href = f"{rel_root}index.html" if rel_root else "./"
    return f"""<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(desc)}">
  <meta property="og:title" content="{html.escape(title)}">
  <meta property="og:description" content="{html.escape(desc)}">
  <meta property="og:type" content="article">
  {naver_verify_tag}
  {canon_tag}
  <link rel="stylesheet" href="{rel_root}style.css">
</head>
<body>
  <header class="site-header">
    <div class="container header-inner">
      <a class="site-title" href="{home_href}">
        <span class="brand-mark">노</span>
        <span>{html.escape(SITE_TITLE)}</span>
      </a>
      <nav class="site-nav" aria-label="주요 메뉴">
        <a href="{home_href}">글 목록</a>
        <a href="{rel_root}about">소개</a>
      </nav>
    </div>
  </header>
  <main class="container">
    {body}
  </main>
  <footer>
    <div class="container">
      <p>© 2026 {html.escape(SITE_TITLE)} · 본 사이트의 정보는 공개 안내 기준이며 실제 신고·신청 전 공식 기관 안내를 확인하세요.</p>
      <div class="footer-links">
        <a href="{rel_root}about">소개</a>
        <a href="{rel_root}privacy">개인정보처리방침</a>
      </div>
    </div>
  </footer>
</body>
</html>
"""


def main():
    posts = []
    for path in sorted(POSTS_DIR.glob("*.md"), reverse=True):
        post = parse_post(path.read_text(encoding="utf-8"))
        if not post["slug"]:
            post["slug"] = path.stem
        posts.append(post)

    posts.sort(key=lambda p: p["date"], reverse=True)

    categories = []
    for p in posts:
        if p["category"] not in categories:
            categories.append(p["category"])

    for idx, post in enumerate(posts):
        tag_html = "".join(f'<span class="tag">#{html.escape(t)}</span>' for t in post["tags"])
        others = [p for i, p in enumerate(posts) if i != idx]
        same_cat = [p for p in others if p["category"] == post["category"]]
        diff_cat = [p for p in others if p["category"] != post["category"]]
        related = (same_cat + diff_cat)[:3]
        related_cards = "".join(
            f"""<a class="related-card" href="../articles/{html.escape(rp['slug'])}">
  <span class="cat-badge">{html.escape(rp['category'])}</span>
  <div class="related-card-title">{html.escape(rp['title'])}</div>
</a>"""
            for rp in related
        )
        related_html = (
            f"""<section class="related-section">
  <h3>함께 보면 좋은 글</h3>
  <div class="related-grid">{related_cards}</div>
</section>"""
            if related
            else ""
        )

        article_body = f"""<a class="back-link" href="../index.html">← 전체 글 목록</a>
<div class="article-wrap">
  <article>
    <div class="article-cat"><span class="cat-badge">{html.escape(post['category'])}</span></div>
    <h1>{html.escape(post["title"])}</h1>
    <div class="meta">
      <time datetime="{html.escape(post["date"])}">{html.escape(post["date"])}</time>
      {tag_html}
    </div>
    {post["html"]}
  </article>
</div>
{related_html}"""
        url = f"{SITE_URL}/articles/{post['slug']}"
        out_html = page_shell(
            f"{post['title']} | {SITE_TITLE}",
            post["summary"] or SITE_DESC,
            article_body,
            rel_root="../",
            canonical=url,
        )
        (OUT_POSTS_DIR / f"{post['slug']}.html").write_text(out_html, encoding="utf-8")

    filter_buttons = ['<button class="filter-btn active" type="button" data-cat="전체">전체</button>']
    for cat in categories:
        filter_buttons.append(
            f'<button class="filter-btn" type="button" data-cat="{html.escape(cat)}">{html.escape(cat)}</button>'
        )

    items = []
    for post in posts:
        tag_html = "".join(f'<span class="tag">#{html.escape(t)}</span>' for t in post["tags"][:3])
        search_blob = f"{post['title']} {post['summary']} {post['category']} {' '.join(post['tags'])}".lower()
        items.append(f"""<li class="post-card" data-cat="{html.escape(post['category'])}" data-search="{html.escape(search_blob)}">
  <div class="post-card-top">
    <span class="cat-badge">{html.escape(post['category'])}</span>
    <time class="meta" datetime="{html.escape(post['date'])}">{html.escape(post['date'])}</time>
  </div>
  <h2><a href="articles/{html.escape(post['slug'])}">{html.escape(post['title'])}</a></h2>
  <p>{html.escape(post['summary'])}</p>
  <div class="meta">{tag_html}</div>
</li>""")

    index_body = f"""<section class="hero">
  <span class="hero-badge">공식 원문 교차 검증</span>
  <h1>복잡한 직장·생활 정보,<br>한눈에 쉽게 정리합니다.</h1>
  <p>{html.escape(SITE_DESC)}</p>
  <div class="hero-stats">
    <span class="stat-pill">검증된 글 {len(posts)}편</span>
    <span class="stat-pill">2026·2027 최신 기준</span>
    <span class="stat-pill">공식 출처 링크 수록</span>
  </div>
</section>

<section class="toolbar" aria-label="검색 및 카테고리 필터">
  <div class="search-row">
    <input id="searchInput" class="search-input" type="search" placeholder="예: 연말정산, 국민연금, 최저임금, 월세" aria-label="글 검색">
  </div>
  <div class="filter-pills" id="filterPills">
    {"".join(filter_buttons)}
  </div>
</section>

<p class="result-count" id="resultCount">총 {len(posts)}개의 글</p>
<ul class="post-list" id="postList">{"".join(items)}</ul>
<div class="empty-state" id="emptyState">조건에 맞는 글이 없습니다. 다른 검색어나 카테고리를 눌러 보세요.</div>

<script>
(function () {{
  const input = document.getElementById('searchInput');
  const buttons = Array.from(document.querySelectorAll('.filter-btn'));
  const cards = Array.from(document.querySelectorAll('.post-card'));
  const countEl = document.getElementById('resultCount');
  const emptyEl = document.getElementById('emptyState');
  let activeCat = '전체';

  function applyFilter() {{
    const q = (input.value || '').trim().toLowerCase();
    let visible = 0;
    cards.forEach((card) => {{
      const catOk = activeCat === '전체' || card.dataset.cat === activeCat;
      const qOk = !q || (card.dataset.search || '').includes(q);
      const show = catOk && qOk;
      card.style.display = show ? '' : 'none';
      if (show) visible += 1;
    }});
    countEl.textContent = '총 ' + visible + '개의 글';
    emptyEl.style.display = visible === 0 ? 'block' : 'none';
  }}

  input.addEventListener('input', applyFilter);
  buttons.forEach((btn) => {{
    btn.addEventListener('click', () => {{
      buttons.forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      activeCat = btn.dataset.cat;
      applyFilter();
    }});
  }});
}})();
</script>"""
    (ROOT / "index.html").write_text(
        page_shell(SITE_TITLE, SITE_DESC, index_body, rel_root="", canonical=f"{SITE_URL}/"),
        encoding="utf-8",
    )

    about_body = f"""<a class="back-link" href="index.html">← 전체 글 목록</a>
<div class="article-wrap">
  <article>
    <h1>소개</h1>
    <p><strong>{html.escape(SITE_TITLE)}</strong>은 직장인과 일반 소비자가 자주 헷갈리는 연말정산, 세금, 4대보험, 최저임금, 정부 지원금, 생활 행정을 공식 원문 기준으로 검증해 알기 쉽게 정리하는 정보 블로그입니다.</p>
    <h2>작성 원칙</h2>
    <ul>
      <li><strong>공식 원문 확인</strong>: 국세청, 고용노동부, 보건복지부, 대한민국 정책브리핑, 국가법령정보센터 등 공식 기관 자료를 교차 확인합니다.</li>
      <li><strong>쉬운 설명</strong>: 어려운 제도·세무 용어를 처음 보는 분도 이해할 수 있게 표와 예시로 풀어 씁니다.</li>
      <li><strong>출처 명시</strong>: 모든 글 하단에 참고한 공식 출처 링크와 기준 날짜를 함께 표시합니다.</li>
    </ul>
    <h2>이용 시 참고사항</h2>
    <p>본 사이트의 글은 일반 정보 제공을 목적으로 하며 개별 사안에 대한 세무·법률 자문이 아닙니다. 실제 신고·신청 전에는 소속 기관 또는 공식 안내를 최종 기준으로 확인해 주세요.</p>
  </article>
</div>"""
    (ROOT / "about.html").write_text(
        page_shell(f"소개 | {SITE_TITLE}", f"{SITE_TITLE} 소개 및 작성 원칙", about_body, rel_root="", canonical=f"{SITE_URL}/about"),
        encoding="utf-8",
    )

    privacy_body = f"""<a class="back-link" href="index.html">← 전체 글 목록</a>
<div class="article-wrap">
  <article>
    <h1>개인정보처리방침</h1>
    <p>본 사이트는 이용자의 개인정보를 중요하게 생각하며, 관련 법령을 준수합니다. 본 방침은 2026년 12월 23일부터 적용됩니다.</p>
    <h2>1. 수집하는 개인정보</h2>
    <p>본 사이트는 별도의 회원가입, 댓글, 뉴스레터 기능을 운영하지 않으며 이름·전화번호·이메일 등 개인정보를 직접 수집하거나 저장하지 않습니다.</p>
    <h2>2. 쿠키 및 제3자 서비스 안내</h2>
    <p>본 사이트는 정적 웹페이지로 운영되며, 접속 품질·보안 유지를 위해 호스팅 서비스(Cloudflare)가 기본 접속 로그(IP 주소, 접속 시각 등)를 처리할 수 있습니다.</p>
    <p>향후 광고 서비스(예: Google 애드센스) 또는 방문 분석 도구가 도입될 경우, 제3자 제공업체가 쿠키를 사용해 관심 기반 광고를 게재할 수 있으며 이용자는 브라우저 설정 또는 Google 광고 설정에서 맞춤형 광고를 거부할 수 있습니다. 도입 시 본 방침을 즉시 갱신하여 안내합니다.</p>
    <h2>3. 외부 링크</h2>
    <p>본 사이트의 글에는 정부 기관 등 외부 사이트로 연결되는 링크가 포함될 수 있습니다. 외부 사이트의 개인정보 처리에 대해서는 해당 사이트의 정책이 적용됩니다.</p>
    <h2>4. 방침 변경 안내</h2>
    <p>법령·서비스 변경으로 본 방침 내용이 달라질 경우 본 페이지에 시행일과 함께 변경 사항을 공지합니다.</p>
  </article>
</div>"""
    (ROOT / "privacy.html").write_text(
        page_shell(f"개인정보처리방침 | {SITE_TITLE}", f"{SITE_TITLE} 개인정보처리방침", privacy_body, rel_root="", canonical=f"{SITE_URL}/privacy"),
        encoding="utf-8",
    )

    urls = (
        [f"{SITE_URL}/", f"{SITE_URL}/about", f"{SITE_URL}/privacy"]
        + [f"{SITE_URL}/articles/{p['slug']}" for p in posts]
    )
    sitemap = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in urls:
        sitemap.append(f"  <url><loc>{html.escape(u)}</loc></url>")
    sitemap.append("</urlset>")
    (ROOT / "sitemap.xml").write_text("\n".join(sitemap), encoding="utf-8")

    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n", encoding="utf-8")
    print(f"Built {len(posts)} post(s).")


if __name__ == "__main__":
    main()
