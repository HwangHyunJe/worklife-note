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
CF_WEB_ANALYTICS_SNIPPET = (
    "<!-- Cloudflare Web Analytics -->"
    "<script type='module' src='https://static.cloudflareinsights.com/beacon.min.js' "
    "data-cf-beacon='{\"token\": \"b16f76b2502a4a798ecdcd55bf7ad107\"}'></script>"
    "<!-- End Cloudflare Web Analytics -->"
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
      <a class="site-title" href="{home_href}">{html.escape(SITE_TITLE)}</a>
      <nav class="site-nav" aria-label="주요 메뉴">
        <a href="{home_href}">글 목록</a>
        <a href="{rel_root}calculator">계산기</a>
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
  {CF_WEB_ANALYTICS_SNIPPET}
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

    calc_body = f"""<a class="back-link" href="index.html">← 전체 글 목록</a>
<section class="hero">
  <h1>2027 직장인 무료 계산기</h1>
  <p>복잡한 4대보험, 최저임금·주휴수당, 월세 세액공제를 공식 요율 그대로 바로 계산해 보세요.</p>
  <div class="hero-stats">
    <span class="stat-pill">국민연금 10.0% 반영</span>
    <span class="stat-pill">최저임금 10,700원</span>
    <span class="stat-pill">월세 공제 1,400만원 비교</span>
  </div>
</section>

<div class="filter-pills" id="calcTabs" style="margin-bottom:18px;">
  <button class="filter-btn active" type="button" data-tab="insurance">4대보험·월급</button>
  <button class="filter-btn" type="button" data-tab="wage">최저임금·주휴수당</button>
  <button class="filter-btn" type="button" data-tab="rent">월세 세액공제</button>
</div>

<!-- 1. 4대보험 계산기 -->
<section class="article-wrap calc-panel" id="panel-insurance">
  <h2 style="margin-top:0;">2027년 4대보험 근로자 공제액 계산기</h2>
  <p style="font-size:14px;color:var(--text-soft);">국민연금(5.0%), 건강보험(3.595%), 장기요양(건보료의 13.90%), 고용보험(현행 0.9% / 인상안 1.0% 선택) 기준으로 <strong>2026년 vs 2027년 차이</strong>를 계산합니다. (소득세·지방소득세 제외, 10원 미만 절사 단순 계산)</p>
  <div style="display:grid;gap:12px;margin:18px 0;">
    <label style="display:grid;gap:6px;font-size:14px;font-weight:700;">
      월 급여 (세전, 원)
      <input id="insSalary" class="search-input" type="number" value="3000000" min="0" step="10000">
    </label>
    <label style="display:grid;gap:6px;font-size:14px;font-weight:700;">
      비과세 수당 (예: 식대, 원)
      <input id="insNonTax" class="search-input" type="number" value="200000" min="0" step="10000">
    </label>
    <label style="display:flex;align-items:center;gap:8px;font-size:14px;font-weight:600;cursor:pointer;">
      <input id="insEmpNew" type="checkbox">
      고용보험 2.0% 개정안 적용 가정 (근로자 0.9% → 1.0%, 2026.12.23 기준 공포 전)
    </label>
  </div>
  <div class="table-wrap" id="insResult"></div>
  <p style="font-size:13px;color:var(--muted);margin-bottom:0;">참고: <a href="articles/social-insurance-rates-2027">2027년 4대보험료율 총정리 글 보기 →</a></p>
</section>

<!-- 2. 최저임금·주휴수당 계산기 -->
<section class="article-wrap calc-panel" id="panel-wage" style="display:none;">
  <h2 style="margin-top:0;">2027년 최저임금·주휴수당 계산기</h2>
  <p style="font-size:14px;color:var(--text-soft);">2027년 최저시급 <strong>10,700원</strong>이 기본값으로 들어가 있습니다. 주 15시간 이상 개근 시 주휴수당이 자동 계산됩니다.</p>
  <div style="display:grid;gap:12px;margin:18px 0;">
    <label style="display:grid;gap:6px;font-size:14px;font-weight:700;">
      시급 (원)
      <input id="wageHourly" class="search-input" type="number" value="10700" min="0" step="100">
    </label>
    <label style="display:grid;gap:6px;font-size:14px;font-weight:700;">
      1일 근무시간 (시간)
      <input id="wageDailyHours" class="search-input" type="number" value="8" min="0" max="24" step="0.5">
    </label>
    <label style="display:grid;gap:6px;font-size:14px;font-weight:700;">
      주 근무일수 (일)
      <input id="wageDays" class="search-input" type="number" value="5" min="1" max="7" step="1">
    </label>
  </div>
  <div class="table-wrap" id="wageResult"></div>
  <p style="font-size:13px;color:var(--muted);margin-bottom:0;">참고: <a href="articles/minimum-wage-2027">2027년 최저임금 10,700원 총정리 글 보기 →</a></p>
</section>

<!-- 3. 월세 세액공제 계산기 -->
<section class="article-wrap calc-panel" id="panel-rent" style="display:none;">
  <h2 style="margin-top:0;">월세 세액공제 비교 계산기 (2026년 vs 2027년)</h2>
  <p style="font-size:14px;color:var(--text-soft);">무주택 세대주·기준요건 충족을 가정한 단순 예상액입니다. 2026년 귀속(한도 1,000만 원)과 2027년 귀속(한도 1,400만 원)을 비교합니다.</p>
  <div style="display:grid;gap:12px;margin:18px 0;">
    <label style="display:grid;gap:6px;font-size:14px;font-weight:700;">
      월세액 (원, 관리비 제외)
      <input id="rentMonthly" class="search-input" type="number" value="1000000" min="0" step="50000">
    </label>
    <label style="display:grid;gap:6px;font-size:14px;font-weight:700;">
      납입 개월 수
      <input id="rentMonths" class="search-input" type="number" value="12" min="1" max="12" step="1">
    </label>
    <label style="display:grid;gap:6px;font-size:14px;font-weight:700;">
      총급여 구간 (근로소득 기준)
      <select id="rentBracket" class="search-input">
        <option value="0.17">5,500만 원 이하 (공제율 17%)</option>
        <option value="0.15">5,500만 원 초과 ~ 8,000만 원 이하 (공제율 15%)</option>
      </select>
    </label>
  </div>
  <div class="table-wrap" id="rentResult"></div>
  <p style="font-size:13px;color:var(--muted);margin-bottom:0;">참고: <a href="articles/rent-tax-credit-2026-2027">월세 1,400만원 세액공제 비교 글 보기 →</a></p>
</section>

<script>
(function () {{
  const won = (n) => Math.floor(n).toLocaleString('ko-KR') + '원';
  const floor10 = (n) => Math.floor(n / 10) * 10;

  // Tabs
  const tabs = Array.from(document.querySelectorAll('#calcTabs .filter-btn'));
  const panels = Array.from(document.querySelectorAll('.calc-panel'));
  tabs.forEach((btn) => {{
    btn.addEventListener('click', () => {{
      tabs.forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      const target = 'panel-' + btn.dataset.tab;
      panels.forEach((p) => {{ p.style.display = p.id === target ? '' : 'none'; }});
    }});
  }});

  // 1. Insurance
  function calcIns() {{
    const salary = Math.max(0, Number(document.getElementById('insSalary').value) || 0);
    const nonTax = Math.max(0, Number(document.getElementById('insNonTax').value) || 0);
    const base = Math.max(0, salary - nonTax);
    const empNew = document.getElementById('insEmpNew').checked;

    const np26 = floor10(base * 0.0475);
    const np27 = floor10(base * 0.05);
    const hi26 = floor10(base * 0.03595);
    const hi27 = floor10(base * 0.03595);
    const lt26 = floor10(hi26 * 0.1314);
    const lt27 = floor10(hi27 * 0.1390);
    const ei26 = floor10(base * 0.009);
    const ei27 = floor10(base * (empNew ? 0.01 : 0.009));

    const sum26 = np26 + hi26 + lt26 + ei26;
    const sum27 = np27 + hi27 + lt27 + ei27;
    const diff = sum27 - sum26;

    document.getElementById('insResult').innerHTML = `
      <table>
        <thead><tr><th>항목 (과세 기준 ${{won(base)}})</th><th>2026년</th><th>2027년</th><th>차이</th></tr></thead>
        <tbody>
          <tr><td>국민연금</td><td>${{won(np26)}}</td><td>${{won(np27)}}</td><td>+${{won(np27 - np26)}}</td></tr>
          <tr><td>건강보험</td><td>${{won(hi26)}}</td><td>${{won(hi27)}}</td><td>0원</td></tr>
          <tr><td>장기요양보험</td><td>${{won(lt26)}}</td><td>${{won(lt27)}}</td><td>+${{won(lt27 - lt26)}}</td></tr>
          <tr><td>고용보험 (실업급여)</td><td>${{won(ei26)}}</td><td>${{won(ei27)}}</td><td>${{ei27 - ei26 > 0 ? '+' + won(ei27 - ei26) : '0원'}}</td></tr>
          <tr><td><strong>4대보험 공제 합계</strong></td><td><strong>${{won(sum26)}}</strong></td><td><strong>${{won(sum27)}}</strong></td><td><strong>+${{won(diff)}}</strong></td></tr>
          <tr><td><strong>세전 기준 (소득세 제외)</strong></td><td><strong>${{won(salary - sum26)}}</strong></td><td><strong>${{won(salary - sum27)}}</strong></td><td><strong>-${{won(diff)}}</strong></td></tr>
        </tbody>
      </table>`;
  }}
  ['insSalary', 'insNonTax', 'insEmpNew'].forEach((id) => {{
    document.getElementById(id).addEventListener('input', calcIns);
    document.getElementById(id).addEventListener('change', calcIns);
  }});
  calcIns();

  // 2. Wage & holiday allowance
  function calcWage() {{
    const hourly = Math.max(0, Number(document.getElementById('wageHourly').value) || 0);
    const daily = Math.max(0, Number(document.getElementById('wageDailyHours').value) || 0);
    const days = Math.max(0, Number(document.getElementById('wageDays').value) || 0);
    const weeklyHours = daily * days;
    const eligible = weeklyHours >= 15;
    const holidayHours = eligible ? Math.min(weeklyHours, 40) / 40 * 8 : 0;
    const weeklyBase = weeklyHours * hourly;
    const weeklyHoliday = holidayHours * hourly;
    const weeklyTotal = weeklyBase + weeklyHoliday;
    const effHourly = weeklyHours > 0 ? weeklyTotal / weeklyHours : 0;
    const monthlyEst = weeklyTotal * (365 / 7 / 12);

    document.getElementById('wageResult').innerHTML = `
      <table>
        <thead><tr><th>항목</th><th>계산 결과</th></tr></thead>
        <tbody>
          <tr><td>주 소정근로시간</td><td>${{weeklyHours.toFixed(1)}}시간</td></tr>
          <tr><td>주휴수당 대상 여부 (주 15시간 이상)</td><td>${{eligible ? '대상 (주휴 ' + holidayHours.toFixed(1) + '시간)' : '미대상'}}</td></tr>
          <tr><td>주 기본급</td><td>${{won(weeklyBase)}}</td></tr>
          <tr><td>주휴수당 (주 1회)</td><td>${{won(weeklyHoliday)}}</td></tr>
          <tr><td><strong>주 합계 (세전)</strong></td><td><strong>${{won(weeklyTotal)}}</strong></td></tr>
          <tr><td>주휴 포함 환산 시급</td><td>${{won(effHourly)}}</td></tr>
          <tr><td><strong>월 예상 급여 (평균 4.345주, 세전)</strong></td><td><strong>${{won(monthlyEst)}}</strong></td></tr>
        </tbody>
      </table>`;
  }}
  ['wageHourly', 'wageDailyHours', 'wageDays'].forEach((id) => {{
    document.getElementById(id).addEventListener('input', calcWage);
  }});
  calcWage();

  // 3. Rent tax credit
  function calcRent() {{
    const monthly = Math.max(0, Number(document.getElementById('rentMonthly').value) || 0);
    const months = Math.max(0, Math.min(12, Number(document.getElementById('rentMonths').value) || 0));
    const rate = Number(document.getElementById('rentBracket').value) || 0.15;
    const annual = monthly * months;
    const cap26 = Math.min(annual, 10000000);
    const cap27 = Math.min(annual, 14000000);
    const credit26 = cap26 * rate;
    const credit27 = cap27 * rate;
    const diff = credit27 - credit26;

    document.getElementById('rentResult').innerHTML = `
      <table>
        <thead><tr><th>항목 (연 월세 ${{won(annual)}})</th><th>2026년 귀속</th><th>2027년 귀속</th></tr></thead>
        <tbody>
          <tr><td>공제 대상 한도</td><td>10,000,000원</td><td>14,000,000원</td></tr>
          <tr><td>적용 월세액</td><td>${{won(cap26)}}</td><td>${{won(cap27)}}</td></tr>
          <tr><td>공제율</td><td>${{Math.round(rate * 100)}}%</td><td>${{Math.round(rate * 100)}}%</td></tr>
          <tr><td><strong>예상 세액공제액</strong></td><td><strong>${{won(credit26)}}</strong></td><td><strong>${{won(credit27)}}</strong></td></tr>
          <tr><td><strong>2027년 추가 혜택</strong></td><td colspan="2"><strong>+${{won(diff)}}</strong></td></tr>
        </tbody>
      </table>`;
  }}
  ['rentMonthly', 'rentMonths', 'rentBracket'].forEach((id) => {{
    document.getElementById(id).addEventListener('input', calcRent);
    document.getElementById(id).addEventListener('change', calcRent);
  }});
  calcRent();
}})();
</script>"""
    (ROOT / "calculator.html").write_text(
        page_shell(
            f"2027 직장인 무료 계산기 (4대보험·최저임금·월세공제) | {SITE_TITLE}",
            "2027년 4대보험 실부담액, 최저임금 10,700원·주휴수당, 월세 1,400만원 세액공제를 바로 계산해 보세요.",
            calc_body,
            rel_root="",
            canonical=f"{SITE_URL}/calculator",
        ),
        encoding="utf-8",
    )

    urls = (
        [f"{SITE_URL}/", f"{SITE_URL}/calculator", f"{SITE_URL}/about", f"{SITE_URL}/privacy"]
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
