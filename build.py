import html
import os
import re
from pathlib import Path

SITE_TITLE = os.environ.get("SITE_TITLE", "직장인 생활노트")
SITE_DESC = os.environ.get("SITE_DESC", "헷갈리는 연말정산, 세금, 지원금, 생활 행정을 쉽게 정리합니다.")
SITE_URL = os.environ.get("SITE_URL", "https://worklife-note.sak11335.workers.dev").rstrip("/")
NAVER_SITE_VERIFICATION = os.environ.get(
    "NAVER_SITE_VERIFICATION",
    "1ca8b67daca3d30874d33822190ec23620c04668",
)

ROOT = Path(__file__).parent
POSTS_DIR = ROOT / "posts"
OUT_POSTS_DIR = ROOT / "articles"
OUT_POSTS_DIR.mkdir(exist_ok=True)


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
    return {
        "title": title,
        "date": meta["date"],
        "slug": meta["slug"],
        "summary": meta["summary"],
        "tags": tags,
        "html": md_to_html(body_lines),
    }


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
  <header>
    <div class="container">
      <a class="site-title" href="{rel_root}index.html">{html.escape(SITE_TITLE)}</a>
      <p class="site-desc">{html.escape(SITE_DESC)}</p>
    </div>
  </header>
  <main class="container">
    {body}
  </main>
  <footer>
    <div class="container">
      <p>© 2026 {html.escape(SITE_TITLE)} · 본 사이트의 정보는 공개 안내 기준이며 실제 신고·신청 전 공식 기관 안내를 확인하세요.</p>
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

    for post in posts:
        tag_html = "".join(f'<span class="tag">#{html.escape(t)}</span>' for t in post["tags"])
        article_body = f"""<a class="back-link" href="../index.html">← 전체 글 목록</a>
<article>
  <h1>{html.escape(post["title"])}</h1>
  <div class="meta">
    <time datetime="{html.escape(post["date"])}">{html.escape(post["date"])}</time>
    {tag_html}
  </div>
  {post["html"]}
</article>"""
        url = f"{SITE_URL}/articles/{post['slug']}"
        out_html = page_shell(
            f"{post['title']} | {SITE_TITLE}",
            post["summary"] or SITE_DESC,
            article_body,
            rel_root="../",
            canonical=url,
        )
        (OUT_POSTS_DIR / f"{post['slug']}.html").write_text(out_html, encoding="utf-8")

    items = []
    for post in posts:
        tag_html = "".join(f'<span class="tag">#{html.escape(t)}</span>' for t in post["tags"][:3])
        items.append(f"""<li class="post-card">
  <h2><a href="articles/{html.escape(post['slug'])}">{html.escape(post['title'])}</a></h2>
  <p>{html.escape(post['summary'])}</p>
  <div class="meta">
    <time datetime="{html.escape(post['date'])}">{html.escape(post['date'])}</time>
    {tag_html}
  </div>
</li>""")

    index_body = f'<ul class="post-list">{"".join(items)}</ul>'
    (ROOT / "index.html").write_text(
        page_shell(SITE_TITLE, SITE_DESC, index_body, rel_root="", canonical=f"{SITE_URL}/"),
        encoding="utf-8",
    )

    urls = [f"{SITE_URL}/"] + [f"{SITE_URL}/articles/{p['slug']}" for p in posts]
    sitemap = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in urls:
        sitemap.append(f"  <url><loc>{html.escape(u)}</loc></url>")
    sitemap.append("</urlset>")
    (ROOT / "sitemap.xml").write_text("\n".join(sitemap), encoding="utf-8")

    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n", encoding="utf-8")
    print(f"Built {len(posts)} post(s).")


if __name__ == "__main__":
    main()
