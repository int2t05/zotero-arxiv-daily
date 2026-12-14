# -*- coding: utf-8 -*-
"""HTML 渲染：页面外壳、归档栏、论文卡片、日报页与全站检索页。"""
from __future__ import annotations

import json
import re
from datetime import date, timedelta
from urllib.parse import urlparse

from ..digest import REPRODUCTION_FIELD, VERDICT_FIELD, DailyDigest, DigestPaper
from .common import SITE_DESCRIPTION, SITE_NAME, WEEKDAYS, esc, safe_url, score_text

RHYTHM_WEEKS = 8
CURVE_WIDTH, CURVE_HEIGHT, CURVE_PAD_X, CURVE_PAD_Y = 200, 48, 5, 6

THEME_INIT_SCRIPT = (
    "<script>(function(){try{var t=localStorage.getItem('zotero-arxiv-theme');"
    "if(t!=='dark'&&t!=='light'){t=window.matchMedia&&window.matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light';}"
    "document.documentElement.dataset.theme=t;"
    "var m=document.querySelector('meta[name=\"theme-color\"]');"
    "if(m){m.setAttribute('content',t==='dark'?'#12131e':'#f7fbfd');}}"
    "catch(e){document.documentElement.dataset.theme='light';}})();</script>"
)

# 线性图标（24×24 描边），每页只内联一次，供 <use> 引用
ICONS = {
    "search": '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.6-3.6"/>',
    "moon": '<path d="M20.5 14.5A8.5 8.5 0 0 1 9.5 3.5a8.5 8.5 0 1 0 11 11z"/>',
    "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 2.5v2M12 19.5v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2.5 12h2M19.5 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
    "code": '<path d="m8.5 8-4 4 4 4M15.5 8l4 4-4 4M13.5 5.5l-3 13"/>',
    "external": '<path d="M14 4h6v6M20 4l-8.5 8.5M18 13.5V19a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5.5"/>',
    "file": '<path d="M14 3H7a1 1 0 0 0-1 1v16a1 1 0 0 0 1 1h10a1 1 0 0 0 1-1V7z"/><path d="M14 3v4h4"/>',
    "chevron": '<path d="m9.5 6 6 6-6 6"/>',
    "up": '<path d="M12 19V5M5.5 11.5 12 5l6.5 6.5"/>',
    "list": '<path d="M8.5 6H20M8.5 12H20M8.5 18H20M4 6h.01M4 12h.01M4 18h.01"/>',
    "close": '<path d="m6 6 12 12M18 6 6 18"/>',
    "rss": '<path d="M4.5 11a8.5 8.5 0 0 1 8.5 8.5M4.5 4.5a15 15 0 0 1 15 15"/><circle cx="5.5" cy="18.5" r="1" fill="currentColor" stroke="none"/>',
}

# 站标：信封里露出一页论文，沿用原站图形，改为站内配色
BRAND_MARK = (
    '<svg class="brand-mark" viewBox="0 0 24 24" aria-hidden="true">'
    '<path class="mark-paper" d="M5 2.75h14v13.5H5z"/>'
    '<rect class="mark-accent" x="7.5" y="5" width="9" height="2" rx="1"/>'
    '<path class="mark-lines" d="M7.5 9.5h9M7.5 12h9"/>'
    '<path class="mark-envelope" d="M2.5 8.75 12 15.25l9.5-6.5V19a1.5 1.5 0 0 1-1.5 1.5H4A1.5 1.5 0 0 1 2.5 19z"/>'
    '<path class="mark-fold" d="m3.2 19.9 6.3-5.6M20.8 19.9l-6.3-5.6"/>'
    "</svg>"
)

_ARXIV_ID_RE = re.compile(r"/(?:abs|pdf)/(\d{4}\.\d{4,5})")
_DOI_RE = re.compile(r"10\.\d{4,9}/\S+")
# DOI 末尾的版本号与 PDF 文件名后缀不属于 DOI 本身，如 ...123456v1.full.pdf、...xxxx/v1
_DOI_TAIL_RE = re.compile(r"(?:/v\d+|v\d+|\.full(?:\.pdf)?)+$")


def _icon(name: str, cls: str = "") -> str:
    classes = f"icon {cls}".strip()
    return f'<svg class="{classes}" aria-hidden="true"><use href="#i-{name}"/></svg>'


def _icon_sprite() -> str:
    symbols = "".join(
        f'<symbol id="i-{name}" viewBox="0 0 24 24">{body}</symbol>'
        for name, body in ICONS.items()
    )
    return f'<svg class="icon-sprite" aria-hidden="true" focusable="false">{symbols}</svg>'


def _weekday(day: str) -> str:
    return WEEKDAYS[date.fromisoformat(day).weekday()]


def _paper_id_label(url: str | None) -> str | None:
    """从原文链接提取可复制的论文编号（arXiv 编号或 DOI）。"""
    if not url:
        return None
    parsed = urlparse(url)
    if "arxiv.org" in parsed.netloc.lower():
        match = _ARXIV_ID_RE.search(parsed.path)
        return f"arXiv:{match.group(1)}" if match else None
    match = _DOI_RE.search(parsed.path)
    if not match:
        return None
    return "DOI:" + _DOI_TAIL_RE.sub("", match.group(0).rstrip("/"))


def _repo_slug(url: str | None) -> str | None:
    """GitHub 仓库链接的 owner/repo 短名。"""
    if not url:
        return None
    parts = [part for part in urlparse(url).path.split("/") if part]
    return "/".join(parts[:2]) if len(parts) >= 2 else None


def _page_shell(
    *,
    title: str,
    description: str,
    body: str,
    prefix: str,
    canonical: str,
    total_days: int,
    scripts: tuple[str, ...] = ("app.js",),
) -> str:
    script_tags = "\n  ".join(
        f'<script src="{prefix}assets/{name}" defer></script>' for name in scripts
    )
    return f"""<!DOCTYPE html>
<html lang="zh-CN" data-theme="light">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}">
  <meta name="color-scheme" content="light dark">
  <meta name="theme-color" content="#f7fbfd">
  <link rel="canonical" href="{esc(canonical)}">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="{SITE_NAME}">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{esc(description)}">
  <meta property="og:url" content="{esc(canonical)}">
  <link rel="alternate" type="application/atom+xml" title="{SITE_NAME}" href="{prefix}feed.xml">
  <link rel="icon" type="image/svg+xml" href="{prefix}favicon.svg">
  {THEME_INIT_SCRIPT}
  <link rel="stylesheet" href="{prefix}assets/tokens.css">
  <link rel="stylesheet" href="{prefix}assets/site.css">
</head>
<body>
  <a class="skip-link" href="#main">跳到正文</a>
  {_icon_sprite()}
  <div class="brand-bar" aria-hidden="true"></div>
  <header class="site-header">
    <div class="header-inner">
      <a class="brand-link" href="{prefix}index.html">{BRAND_MARK}<span>{SITE_NAME}</span></a>
      <nav class="site-nav" aria-label="站点导航">
        <a class="nav-link" href="{prefix}search.html">{_icon("search")}<span>检索</span></a>
        <span class="nav-meta">已归档 <b>{total_days}</b> 期</span>
        <button class="icon-btn theme-toggle" type="button" data-theme-toggle aria-label="切换深浅主题">{_icon("moon", "icon-moon")}{_icon("sun", "icon-sun")}</button>
      </nav>
    </div>
    <div class="reading-progress" aria-hidden="true"><span data-progress></span></div>
  </header>
  {body}
  <footer class="site-footer">
    <p>Zotero arXiv Daily · 基于兴趣画像重排与结构化速览</p>
    <nav class="footer-links" aria-label="订阅与检索">
      <a href="{prefix}feed.xml">{_icon("rss")}RSS 订阅</a>
      <a href="{prefix}search.html">{_icon("search")}全站检索</a>
      <span>纯静态生成</span>
    </nav>
  </footer>
  {script_tags}
</body>
</html>
"""


def _render_rhythm(digests: list[DailyDigest], active_day: str, prefix: str) -> str:
    """近 8 周的更新节奏：每列一周，自上而下为周一至周日。"""
    if not digests:
        return ""
    by_day = {digest.day: len(digest.papers) for digest in digests}
    end = date.fromisoformat(digests[0].day)
    start = end - timedelta(days=end.weekday(), weeks=RHYTHM_WEEKS - 1)
    peak = max((count for count in by_day.values() if count), default=1)

    cells = []
    for offset in range(RHYTHM_WEEKS * 7):
        day = start + timedelta(days=offset)
        key = day.isoformat()
        count = by_day.get(key)
        if count is None:
            cells.append('<span class="rhythm-cell is-void"></span>')
            continue
        level = 0 if count == 0 else min(3, 1 + (count - 1) * 3 // peak)
        active = " is-active" if key == active_day else ""
        cells.append(
            f'<a class="rhythm-cell lvl-{level}{active}" href="{prefix}daily/{key}.html" '
            f'title="{key} · {count} 篇" aria-label="{key}，{count} 篇"></a>'
        )
    return (
        '<section class="rail-card rhythm" aria-label="更新节奏">'
        f'<h2 class="rail-title">更新节奏<span class="rail-note">近 {RHYTHM_WEEKS} 周</span></h2>'
        f'<div class="rhythm-grid">{"".join(cells)}</div>'
        '<p class="rhythm-legend"><span>少</span><i class="lvl-1"></i><i class="lvl-2"></i><i class="lvl-3"></i><span>多</span></p>'
        "</section>"
    )


def _archive_link(digest: DailyDigest, active_day: str, prefix: str) -> str:
    if digest.day == active_day:
        attrs = ' class="archive-link is-active" aria-current="page"'
    else:
        attrs = ' class="archive-link"'
    return (
        f'<li><a{attrs} href="{prefix}daily/{digest.day}.html">'
        f'<time datetime="{digest.day}">{digest.day[5:]}</time>'
        f'<span class="archive-weekday">{_weekday(digest.day)}</span>'
        f'<span class="archive-count">{len(digest.papers)}</span></a></li>'
    )


def _render_archive(digests: list[DailyDigest], active_day: str, prefix: str) -> str:
    """左栏：更新节奏 + 按月分组的往期归档。"""
    groups: dict[str, list[DailyDigest]] = {}
    for digest in digests:
        groups.setdefault(digest.day[:7], []).append(digest)

    sections = []
    for month, items in groups.items():
        year, mon = month.split("-")
        links = "".join(_archive_link(item, active_day, prefix) for item in items)
        sections.append(
            f'<section class="archive-group"><h2 class="archive-month">{year} 年 {int(mon)} 月</h2>'
            f'<ul class="archive-list">{links}</ul></section>'
        )
    return (
        '<aside class="archive-sidebar" aria-label="历史推送">'
        f"{_render_rhythm(digests, active_day, prefix)}"
        f'<nav class="archive-nav" aria-label="往期归档">{"".join(sections)}</nav>'
        "</aside>"
    )


def _render_score_curve(papers: list[DigestPaper]) -> str:
    """右栏的相似度分布曲线：横轴名次，纵轴相似度。"""
    if len(papers) < 2 or any(paper.score is None for paper in papers):
        return ""
    scores = [paper.score for paper in papers]
    low, high = min(scores), max(scores)
    span = high - low
    inner_w = CURVE_WIDTH - 2 * CURVE_PAD_X
    inner_h = CURVE_HEIGHT - 2 * CURVE_PAD_Y
    points = []
    for index, score in enumerate(scores):
        x = CURVE_PAD_X + inner_w * index / (len(scores) - 1)
        y = CURVE_HEIGHT / 2 if span == 0 else CURVE_HEIGHT - CURVE_PAD_Y - (score - low) / span * inner_h
        points.append((x, y))

    line = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in points)
    area = f"{line} L{points[-1][0]:.1f} {CURVE_HEIGHT} L{points[0][0]:.1f} {CURVE_HEIGHT} Z"
    coords = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    first_x, first_y = points[0]
    return f"""<figure class="curve" data-score-curve data-points="{coords}" data-scores="{','.join(score_text(s) for s in scores)}" data-plot="{CURVE_PAD_X},{CURVE_PAD_Y},{CURVE_WIDTH - CURVE_PAD_X},{CURVE_HEIGHT - CURVE_PAD_Y}">
          <figcaption class="curve-head"><span>相似度分布</span><span>按名次</span></figcaption>
          <div class="curve-plot">
            <svg viewBox="0 0 {CURVE_WIDTH} {CURVE_HEIGHT}" role="img" aria-label="本期 {len(scores)} 篇论文的相似度随名次下降，首篇 {score_text(scores[0])}，末篇 {score_text(scores[-1])}">
              <line class="curve-base" x1="{CURVE_PAD_X}" y1="{CURVE_HEIGHT}" x2="{CURVE_WIDTH - CURVE_PAD_X}" y2="{CURVE_HEIGHT}"/>
              <path class="curve-area" d="{area}"/>
              <path class="curve-line" d="{line}"/>
              <line class="curve-cross" x1="0" y1="{CURVE_PAD_Y}" x2="0" y2="{CURVE_HEIGHT}" hidden/>
              <circle class="curve-dot" r="4" cx="{first_x:.1f}" cy="{first_y:.1f}" hidden/>
            </svg>
            <div class="curve-hit" tabindex="0" role="slider" aria-label="相似度曲线：左右方向键逐篇查看，回车跳转到该论文" aria-valuemin="1" aria-valuemax="{len(scores)}" aria-valuenow="1"></div>
            <div class="curve-tip" hidden><b></b><span></span></div>
          </div>
          <div class="curve-axis"><span>第 1 篇<b>{score_text(scores[0])}</b></span><span>第 {len(scores)} 篇<b>{score_text(scores[-1])}</b></span></div>
        </figure>"""


def _render_right_rail(papers: list[DigestPaper]) -> str:
    """右栏：本期统计、相似度曲线与可滚动的大纲。"""
    if not papers:
        return ""
    code_total = sum(1 for paper in papers if safe_url(paper.code_url))
    outline_items = "".join(
        f'<li data-outline-item data-has-code="{"1" if safe_url(paper.code_url) else "0"}">'
        f'<a class="outline-link" data-outline-link="paper-{paper.rank}" href="#paper-{paper.rank}" title="{esc(paper.title)}">'
        f'<span class="outline-rank">{paper.rank:02d}</span>'
        f'<span class="outline-text">{esc(paper.title)}</span></a></li>'
        for paper in papers
    )
    return f"""<aside class="right-rail" id="outline" aria-label="本期速览">
      <section class="rail-card rail-card--stats">
        <h2 class="rail-title">本期统计</h2>
        <div class="rail-stats">
          <div class="rail-stat"><div class="rail-stat-val">{len(papers)}</div><div class="rail-stat-lbl">入选论文</div></div>
          <div class="rail-stat"><div class="rail-stat-val">{code_total}</div><div class="rail-stat-lbl">附代码仓</div></div>
        </div>
        {_render_score_curve(papers)}
      </section>
      <nav class="rail-card rail-card--outline" aria-label="本期大纲">
        <div class="sheet-head">
          <h2 class="rail-title">本期大纲 <span class="rail-count">{len(papers)}</span></h2>
          <button class="icon-btn" type="button" data-sheet-close aria-label="关闭大纲">{_icon("close")}</button>
        </div>
        <ol class="outline-list">{outline_items}</ol>
      </nav>
    </aside>"""


def _render_toolbar(papers: list[DigestPaper]) -> str:
    code_count = sum(1 for paper in papers if safe_url(paper.code_url))
    return f"""<div class="toolbar">
      <div class="toolbar-main">
        <label class="search-field">
          {_icon("search")}
          <input type="search" data-paper-search placeholder="筛选本期：标题、作者、机构或速览" aria-label="筛选本期论文" autocomplete="off">
          <kbd aria-hidden="true">/</kbd>
        </label>
        <button class="pill-btn" type="button" data-code-only aria-pressed="false">{_icon("code")}仅看含代码 <span class="pill-count">{code_count}</span></button>
        <button class="pill-btn" type="button" data-expand-abstracts aria-pressed="false"><span data-expand-label>展开摘要</span></button>
      </div>
      <p class="filter-status" data-filter-status role="status" aria-live="polite">共 {len(papers)} 篇</p>
    </div>"""


def _render_paper_card(paper: DigestPaper) -> str:
    """期刊风论文卡片：名次与相似度、标题与出处、结构化速览、折叠摘要。"""
    url = safe_url(paper.url)
    pdf_url = safe_url(paper.pdf_url)
    code_url = safe_url(paper.code_url)
    has_code = "1" if code_url else "0"

    badges = [
        f'<span class="paper-rank">#{paper.rank:02d}</span>',
        f'<span class="score-badge">相似度 <b>{esc(score_text(paper.score))}</b></span>',
    ]
    if code_url:
        badges.append(f'<span class="code-badge">{_icon("code")}含代码</span>')

    actions = []
    if url:
        actions.append(
            f'<a class="action-link action-link--primary" href="{esc(url)}" target="_blank" '
            f'rel="noopener noreferrer">原文{_icon("external")}</a>'
        )
    if pdf_url:
        actions.append(
            f'<a class="action-link" href="{esc(pdf_url)}" target="_blank" '
            f'rel="noopener noreferrer">{_icon("file")}PDF</a>'
        )
    if code_url:
        slug = _repo_slug(code_url)
        title_attr = f' title="{esc(slug)}"' if slug else ""
        actions.append(
            f'<a class="action-link" href="{esc(code_url)}" target="_blank" '
            f'rel="noopener noreferrer"{title_attr}>{_icon("code")}代码仓库</a>'
        )

    title_html = (
        f'<a href="{esc(url)}" target="_blank" rel="noopener noreferrer">{esc(paper.title)}</a>'
        if url
        else esc(paper.title)
    )

    byline = []
    if paper.authors:
        byline.append(f'<span class="paper-authors">{esc(", ".join(paper.authors))}</span>')
    if paper.affiliations:
        byline.append(f'<span class="paper-affils">{esc("; ".join(paper.affiliations))}</span>')
    paper_id = _paper_id_label(url)
    if paper_id:
        byline.append(f'<span class="paper-id">{esc(paper_id)}</span>')
    byline_html = f'<p class="paper-byline">{"".join(byline)}</p>' if byline else ""

    rows = []
    for label, value in paper.fields:
        if label == VERDICT_FIELD:
            kind = " overview-row--verdict"
        elif label == REPRODUCTION_FIELD:
            kind = " overview-row--repro"
        else:
            kind = ""
        rows.append(f'<div class="overview-row{kind}"><dt>{esc(label)}</dt><dd>{esc(value)}</dd></div>')
    overview_html = f'<dl class="overview">{"".join(rows)}</dl>' if rows else ""

    abstract_html = ""
    if paper.abstract:
        abstract_html = (
            '<details class="abstract-box">'
            "<summary>查看英文原始摘要</summary>"
            f'<div class="abstract-text" lang="en">{esc(paper.abstract)}</div>'
            "</details>"
        )

    return (
        f'<article class="paper-card" id="paper-{paper.rank}" tabindex="-1" data-paper-card data-has-code="{has_code}">'
        '<header class="paper-top">'
        f'<div class="paper-badges">{"".join(badges)}</div>'
        f'<div class="paper-actions">{"".join(actions)}</div>'
        "</header>"
        f'<h2 class="paper-title" lang="en">{title_html}</h2>'
        f"{byline_html}{overview_html}{abstract_html}"
        "</article>"
    )


def _render_pagers(digest: DailyDigest, digests: list[DailyDigest], prefix: str) -> tuple[str, str]:
    """返回（页首紧凑翻页, 页尾完整翻页）。"""
    days = [item.day for item in digests]
    position = days.index(digest.day)
    older = days[position + 1] if position + 1 < len(days) else None
    newer = days[position - 1] if position > 0 else None

    chips = []
    if older:
        chips.append(
            f'<a class="pager-chip" href="{prefix}daily/{older}.html" rel="prev" '
            f'aria-label="上一期 {older}">{_icon("chevron", "icon-flip")}{older[5:]}</a>'
        )
    if newer:
        chips.append(
            f'<a class="pager-chip" href="{prefix}daily/{newer}.html" rel="next" '
            f'aria-label="下一期 {newer}">{newer[5:]}{_icon("chevron")}</a>'
        )
    top = f'<nav class="pager-top" aria-label="期次导航">{"".join(chips)}</nav>' if chips else ""

    links = []
    if older:
        links.append(
            f'<a class="pager-link" href="{prefix}daily/{older}.html" rel="prev">'
            f'<span class="pager-dir">上一期</span><span class="pager-date">{older}</span></a>'
        )
    if newer:
        links.append(
            f'<a class="pager-link pager-link--next" href="{prefix}daily/{newer}.html" rel="next">'
            f'<span class="pager-dir">下一期</span><span class="pager-date">{newer}</span></a>'
        )
    bottom = f'<nav class="pager" aria-label="期次导航">{"".join(links)}</nav>' if links else ""
    return top, bottom


def _render_empty_digest(digest: DailyDigest) -> str:
    """空期页面。默认说明之外再补一句节奏提示；已有具体说明时不重复解释。"""
    note = digest.note or "今日无匹配的新论文（或数据源暂不可用）。"
    hint = ""
    if not digest.note or digest.note.startswith("今日无匹配的新论文"):
        hint = '<p class="empty-state-hint">arXiv 周末与节假日不发布新公告，空期属于正常节奏。</p>'
    return (
        '<div class="empty-state">'
        '<p class="empty-state-title">本期无新增匹配论文</p>'
        f'<p class="empty-state-desc">{esc(note)}</p>'
        f"{hint}"
        "</div>"
    )


def render_digest_page(
    digest: DailyDigest,
    digests: list[DailyDigest],
    *,
    prefix: str,
    site_url: str,
    is_home: bool,
) -> str:
    """渲染单日日报页；首页复用最新一期，导语换成“最新推送”。"""
    top_pager, bottom_pager = _render_pagers(digest, digests, prefix)
    if digest.papers:
        toolbar = _render_toolbar(digest.papers)
        cards = "".join(_render_paper_card(paper) for paper in digest.papers)
        content = (
            f'<div class="paper-list">{cards}</div>'
            '<div class="empty-state" data-filter-empty hidden>'
            '<p class="empty-state-title">没有匹配的论文</p>'
            '<p class="empty-state-desc">尝试清空关键词或关闭“仅看含代码”。</p>'
            "</div>"
        )
    else:
        toolbar = ""
        content = _render_empty_digest(digest)

    note = digest.note or f"共 {len(digest.papers)} 篇，按 Zotero 兴趣画像相似度排序。"
    subtitle = f'<span class="weekday-chip">{_weekday(digest.day)}</span>{esc(note)}'
    kicker = "最新推送" if is_home else "每日精选"
    body = f"""<div class="page-shell">
  {_render_archive(digests, digest.day, prefix)}
  <main class="main-column" id="main">
    <header class="page-head">
      <div class="page-head-text">
        <p class="page-kicker">{kicker}</p>
        <h1 class="page-title"><time datetime="{digest.day}">{digest.day}</time><span class="page-title-sep">·</span>arXiv 精选</h1>
        <p class="page-subtitle">{subtitle}</p>
      </div>
      {top_pager}
    </header>
    {toolbar}
    {content}
    {bottom_pager}
  </main>
  {_render_right_rail(digest.papers)}
</div>
<div class="sheet-backdrop" data-sheet-backdrop></div>
<button class="outline-fab" type="button" data-outline-open aria-controls="outline" aria-expanded="false">{_icon("list")}<span>大纲</span></button>
<button class="to-top" type="button" data-to-top aria-label="回到顶部">{_icon("up")}</button>"""

    title = SITE_NAME if is_home else f"{digest.day} · {SITE_NAME}"
    canonical = site_url if is_home else f"{site_url}daily/{digest.day}.html"
    return _page_shell(
        title=title,
        description=digest.note or SITE_DESCRIPTION,
        body=body,
        prefix=prefix,
        canonical=canonical,
        total_days=len(digests),
    )


def render_home_without_digests(*, prefix: str, site_url: str) -> str:
    """没有任何归档时的首页。"""
    body = (
        '<main class="main-column main-column--solo" id="main">'
        '<div class="empty-state">'
        '<p class="empty-state-title">尚无已归档日报</p>'
        '<p class="empty-state-desc">首次定时任务完成后将展示每日论文推送。</p>'
        "</div></main>"
    )
    return _page_shell(
        title=SITE_NAME,
        description=SITE_DESCRIPTION,
        body=body,
        prefix=prefix,
        canonical=site_url,
        total_days=0,
    )


def render_search_page(digests: list[DailyDigest], *, prefix: str, site_url: str, manifest: dict) -> str:
    """全站检索页：标题、作者与机构的跨期次检索。"""
    manifest_json = json.dumps(manifest, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    body = f"""<main class="search-page" id="main">
  <header class="page-head">
    <p class="page-kicker">全站检索</p>
    <h1 class="page-title">检索往期论文</h1>
    <p class="page-subtitle">按标题、作者或机构检索已归档的 {len(digests)} 期日报；进入某期后，可继续按速览内容筛选。</p>
  </header>
  <form class="search-form" role="search" data-global-search action="{prefix}search.html" method="get">
    <label class="search-field search-field--lg">
      {_icon("search")}
      <input type="search" name="q" placeholder="输入标题、作者或机构关键词" aria-label="检索全部期次" autocomplete="off">
    </label>
    <button class="pill-btn" type="button" data-search-code aria-pressed="false">仅看含代码</button>
  </form>
  <p class="search-status" data-search-status role="status" aria-live="polite"></p>
  <div class="search-results" data-search-results></div>
  <noscript><p class="search-hint">全站检索需要启用 JavaScript；也可以直接浏览往期归档。</p></noscript>
</main>
<script type="application/json" id="search-manifest">{manifest_json}</script>"""
    return _page_shell(
        title=f"全站检索 · {SITE_NAME}",
        description="按标题、作者或机构检索已归档的每日 arXiv 精选。",
        body=body,
        prefix=prefix,
        canonical=f"{site_url}search.html",
        total_days=len(digests),
        scripts=("search.js",),
    )
