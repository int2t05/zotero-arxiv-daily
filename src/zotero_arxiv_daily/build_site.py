# -*- coding: utf-8 -*-
"""将 site/daily/*.md 渲染为纯静态 HTML 站点（无 VitePress / Node 依赖）。"""
from __future__ import annotations

import argparse
import html
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse


ASSETS_DIR = Path(__file__).resolve().parent / "assets"

THEME_INIT_SCRIPT = (
    "<script>(function(){try{var t=localStorage.getItem('zotero-arxiv-theme');"
    "if(!t){t=window.matchMedia&&window.matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light';}"
    "document.documentElement.dataset.theme=t;}catch(e){document.documentElement.dataset.theme='light';}})();</script>"
)

ICON_THEME = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<circle cx="12" cy="12" r="4"/>'
    '<path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/>'
    "</svg>"
)


@dataclass
class PaperCard:
    rank: int
    title: str
    score: str
    meta: str
    fields: list[tuple[str, str]] = field(default_factory=list)
    abstract: str = ""
    url: str | None = None
    pdf_url: str | None = None
    code_url: str | None = None


@dataclass
class DailyDigest:
    day: str
    heading: str
    note: str
    papers: list[PaperCard]


def _esc(value: str) -> str:
    return html.escape(str(value), quote=True)


def _unescape_md(value: str) -> str:
    return re.sub(r"\\([\\`*_{}\[\]()<>])", r"\1", value)


def _safe_url(url: str | None) -> str | None:
    if not url:
        return None
    parsed = urlparse(url.strip())
    if parsed.scheme in {"http", "https"} and parsed.netloc:
        return parsed.geturl()
    return None


def parse_daily_markdown(path: Path) -> DailyDigest:
    """解析单日 site/daily/YYYY-MM-DD.md 为结构化论文卡片列表。"""
    text = path.read_text(encoding="utf-8")
    day = path.stem
    heading_match = re.search(r"(?m)^#\s+(.+)$", text)
    heading = heading_match.group(1).strip() if heading_match else f"每日 arXiv 精选 · {day}"

    # 提取开篇说明引用（首条论文之前）
    preamble = text.split("## ", 1)[0]
    note_lines = [
        line.lstrip()[1:].strip()
        for line in preamble.splitlines()
        if line.lstrip().startswith(">")
    ]
    note = " ".join(note_lines).strip()

    blocks = re.findall(
        r"(?ms)^##\s+(\d+)\.\s+(?P<title>.+?)\s*\n(?P<body>.*?)(?=^##\s+\d+\.\s+|\Z)",
        text,
    )
    papers: list[PaperCard] = []
    for rank_str, title_raw, body in blocks:
        score = "-"
        meta = ""
        fields: list[tuple[str, str]] = []

        # 拆出原始摘要
        abstract = ""
        details_match = re.search(
            r"<details>\s*<summary>.*?</summary>(.*?)</details>",
            body,
            flags=re.DOTALL,
        )
        body_no_details = body
        if details_match:
            abstract = "\n".join(
                line.lstrip()[1:].lstrip()
                for line in details_match.group(1).splitlines()
                if line.lstrip().startswith(">")
            ).strip()
            body_no_details = body[: details_match.start()] + body[details_match.end() :]

        # 解析链接行
        links = re.findall(r"\[([^\]]+)\]\(([^)]+)\)", body_no_details)
        url = _safe_url(next((u for label, u in links if label == "原文"), None))
        pdf_url = _safe_url(next((u for label, u in links if label == "PDF"), None))
        code_url = _safe_url(next((u for label, u in links if "代码" in label), None))

        for raw_line in body_no_details.splitlines():
            line = raw_line.strip()
            if not line or line.startswith("[原文]"):
                continue
            if line.startswith("`相似度"):
                score_match = re.search(r"`相似度\s+([^`]+)`", line)
                if score_match:
                    score = score_match.group(1).strip()
                parts = [p.strip() for p in line.split("｜")]
                meta = _unescape_md(" ｜ ".join(parts[1:])) if len(parts) > 1 else ""
                continue
            field_match = re.match(r"^\*\*([^*]+)\*\*[：:]\s*(.+)$", line)
            if field_match:
                fields.append((field_match.group(1).strip(), _unescape_md(field_match.group(2).strip())))

        papers.append(
            PaperCard(
                rank=int(rank_str),
                title=_unescape_md(title_raw.strip()),
                score=score,
                meta=meta,
                fields=fields,
                abstract=abstract,
                url=url,
                pdf_url=pdf_url,
                code_url=code_url,
            )
        )

    return DailyDigest(day=day, heading=heading, note=note, papers=papers)


def _page_shell(title: str, description: str, body_html: str, *, prefix: str, total_days: int) -> str:
    return f"""<!DOCTYPE html>
<html lang="zh-CN" data-theme="light">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{_esc(title)}</title>
  <meta name="description" content="{_esc(description)}">
  <link rel="icon" type="image/svg+xml" href="{prefix}favicon.svg">
  {THEME_INIT_SCRIPT}
  <link rel="stylesheet" href="{prefix}assets/tokens.css">
  <link rel="stylesheet" href="{prefix}assets/site.css">
</head>
<body>
  <div class="brand-bar" aria-hidden="true"></div>
  <header class="site-header">
    <div class="header-inner">
      <a class="brand-link" href="{prefix}index.html">
        <img class="brand-icon" src="{prefix}favicon.svg" alt="" width="22" height="22">
        <span>每日 arXiv 精选</span>
      </a>
      <div class="site-nav">
        <span class="nav-meta">已归档 {total_days} 期</span>
        <button class="theme-toggle" type="button" data-theme-toggle aria-label="切换主题" title="切换主题">
          {ICON_THEME}
        </button>
      </div>
    </div>
  </header>
  {body_html}
  <footer class="site-footer">
    <span>Zotero arXiv Daily · 基于兴趣画像重排与结构化速览</span>
    <span>纯静态生成</span>
  </footer>
  <script src="{prefix}assets/app.js" defer></script>
</body>
</html>
"""


def _render_sidebar(digests: list[DailyDigest], active_day: str, prefix: str) -> str:
    items = []
    for d in digests:
        cls = "archive-link is-active" if d.day == active_day else "archive-link"
        items.append(
            f'<li><a class="{cls}" href="{prefix}daily/{_esc(d.day)}.html">'
            f'<span>{_esc(d.day)}</span><span class="archive-count">{len(d.papers)}</span></a></li>'
        )
    return (
        '<aside class="archive-sidebar" aria-label="历史推送">'
        '<div class="sidebar-label">每日推送</div>'
        f'<ul class="archive-list">{"".join(items)}</ul>'
        "</aside>"
    )


def _render_paper_card(paper: PaperCard) -> str:
    badges = [
        f'<span class="paper-rank">#{paper.rank:02d}</span>',
        f'<span class="score-badge">相似度 {_esc(paper.score)}</span>',
    ]
    if paper.code_url:
        badges.append('<span class="code-badge">含代码</span>')

    actions = []
    if paper.url:
        actions.append(
            f'<a class="action-link action-link--primary" href="{_esc(paper.url)}" '
            'target="_blank" rel="noopener noreferrer">原文</a>'
        )
    if paper.pdf_url:
        actions.append(
            f'<a class="action-link" href="{_esc(paper.pdf_url)}" '
            'target="_blank" rel="noopener noreferrer">PDF</a>'
        )
    if paper.code_url:
        actions.append(
            f'<a class="action-link" href="{_esc(paper.code_url)}" '
            'target="_blank" rel="noopener noreferrer">代码仓库</a>'
        )

    title_html = (
        f'<a href="{_esc(paper.url)}" target="_blank" rel="noopener noreferrer">{_esc(paper.title)}</a>'
        if paper.url
        else _esc(paper.title)
    )
    meta_html = f'<p class="paper-authors">{_esc(paper.meta)}</p>' if paper.meta else ""

    fields_html = ""
    if paper.fields:
        rows = "".join(
            f'<dt class="overview-term">{_esc(k)}</dt><dd class="overview-desc">{_esc(v)}</dd>'
            for k, v in paper.fields
        )
        fields_html = f'<dl class="overview-grid">{rows}</dl>'

    abstract_html = ""
    if paper.abstract:
        abstract_html = (
            '<details class="abstract-box">'
            "<summary>查看英文原始摘要</summary>"
            f'<div class="abstract-text">{_esc(paper.abstract)}</div>'
            "</details>"
        )

    search_blob = _esc(
        " ".join([paper.title, paper.meta, *(v for _, v in paper.fields)])
    )
    has_code = "1" if paper.code_url else "0"
    return (
        f'<article class="paper-card" id="paper-{paper.rank}" data-paper-card data-has-code="{has_code}" data-search="{search_blob}">'
        '<div class="paper-top">'
        f'<div class="paper-badges">{"".join(badges)}</div>'
        f'<div class="paper-actions">{"".join(actions)}</div>'
        "</div>"
        f'<h2 class="paper-title">{title_html}</h2>'
        f"{meta_html}{fields_html}{abstract_html}"
        "</article>"
    )


def render_digest_page(digest: DailyDigest, digests: list[DailyDigest], *, prefix: str, is_home: bool) -> str:
    sidebar = _render_sidebar(digests, digest.day, prefix)
    if digest.papers:
        code_count = sum(1 for p in digest.papers if p.code_url)
        toolbar = (
            '<div class="toolbar">'
            '<div class="toolbar-left">'
            '<input class="search-input" type="search" data-paper-search '
            'placeholder="按标题、作者、机构或速览关键词筛选..." aria-label="筛选论文">'
            f'<button class="pill-btn" type="button" data-code-only aria-pressed="false">仅看含代码 ({code_count})</button>'
            "</div>"
            f'<span class="filter-status" data-filter-status>共 {len(digest.papers)} 篇</span>'
            "</div>"
        )
        cards = "".join(_render_paper_card(p) for p in digest.papers)
        content = (
            f'<div class="paper-list">{cards}</div>'
            '<div class="empty-state is-hidden" data-filter-empty>'
            '<p class="empty-state-title">没有匹配的论文</p>'
            '<p class="empty-state-desc">尝试清空关键词或关闭“仅看含代码”筛选。</p>'
            "</div>"
        )
    else:
        toolbar = ""
        note_text = digest.note or "今日无匹配的新论文（或数据源暂不可用）。"
        content = (
            '<div class="empty-state">'
            '<p class="empty-state-title">本期无新增匹配论文</p>'
            f'<p class="empty-state-desc">{_esc(note_text)}</p>'
            "</div>"
        )

    days = [d.day for d in digests]
    pager_parts = []
    if digest.day in days:
        pos = days.index(digest.day)
        if pos + 1 < len(days):
            older = days[pos + 1]
            pager_parts.append(
                f'<a class="pager-link" href="{prefix}daily/{_esc(older)}.html">'
                '<span class="pager-dir">上一期</span>'
                f'<span class="pager-date">{_esc(older)}</span></a>'
            )
        if pos > 0:
            newer = days[pos - 1]
            pager_parts.append(
                f'<a class="pager-link pager-link--next" href="{prefix}daily/{_esc(newer)}.html">'
                '<span class="pager-dir">下一期</span>'
                f'<span class="pager-date">{_esc(newer)}</span></a>'
            )
    pager = f'<nav class="pager" aria-label="期次导航">{"".join(pager_parts)}</nav>' if pager_parts else ""

    kicker = "最新推送" if is_home else "每日精选"
    subtitle = digest.note or f"共 {len(digest.papers)} 篇，按 Zotero 兴趣画像相似度排序。"
    code_total = sum(1 for p in digest.papers if p.code_url)
    outline_items = "".join(
        f'<li data-outline-item data-has-code="{"1" if p.code_url else "0"}" '
        f'data-search="{_esc(" ".join([p.title, p.meta, *(v for _, v in p.fields)]))}">'
        f'<a class="top-jump-link" data-outline-link="paper-{p.rank}" href="#paper-{p.rank}" title="{_esc(p.title)}">'
        f'<span class="outline-rank">#{p.rank:02d}</span>'
        f'<span class="outline-text">{_esc(p.title)}</span>'
        "</a></li>"
        for p in digest.papers
    )
    jump_card = (
        '<section class="rail-card rail-card--outline">'
        f'<div class="rail-title">本期大纲 ({len(digest.papers)})</div>'
        f'<ul class="top-jump-list">{outline_items}</ul>'
        "</section>"
        if outline_items
        else ""
    )
    right_rail = (
        '<aside class="right-rail" aria-label="本期速览">'
        '<section class="rail-card">'
        '<div class="rail-title">本期统计</div>'
        '<div class="rail-stats">'
        f'<div class="rail-stat"><div class="rail-stat-val">{len(digest.papers)}</div><div class="rail-stat-lbl">入选论文</div></div>'
        f'<div class="rail-stat"><div class="rail-stat-val">{code_total}</div><div class="rail-stat-lbl">附代码仓</div></div>'
        "</div></section>"
        f"{jump_card}"
        "</aside>"
    )
    body = (
        '<div class="page-shell">'
        f"{sidebar}"
        '<main class="main-column">'
        '<header class="page-head">'
        f'<div class="page-kicker">{kicker}</div>'
        f'<h1 class="page-title">{_esc(digest.day)} · arXiv 精选</h1>'
        f'<p class="page-subtitle">{_esc(subtitle)}</p>'
        "</header>"
        f"{toolbar}{content}{pager}"
        "</main>"
        f"{right_rail}"
        "</div>"
    )
    title = "每日 arXiv 精选" if is_home else f"{digest.day} · 每日 arXiv 精选"
    return _page_shell(title, subtitle, body, prefix=prefix, total_days=len(digests))


def build_site(site_dir: Path | str = "site", out_dir: Path | str | None = None) -> Path:
    """扫描 site/daily/*.md，生成完整纯静态 HTML 站点到 site/dist/。"""
    site_path = Path(site_dir)
    dist_path = Path(out_dir) if out_dir else site_path / "dist"
    daily_src = site_path / "daily"

    md_files = sorted(daily_src.glob("*.md"), key=lambda p: p.stem, reverse=True) if daily_src.exists() else []
    digests = [parse_daily_markdown(p) for p in md_files]

    if dist_path.exists():
        shutil.rmtree(dist_path)
    (dist_path / "assets").mkdir(parents=True, exist_ok=True)
    (dist_path / "daily").mkdir(parents=True, exist_ok=True)

    for fname in ("tokens.css", "site.css", "app.js"):
        shutil.copy2(ASSETS_DIR / fname, dist_path / "assets" / fname)
    favicon = site_path / "public" / "favicon.svg"
    if favicon.exists():
        shutil.copy2(favicon, dist_path / "favicon.svg")
    (dist_path / ".nojekyll").write_text("", encoding="utf-8")

    for digest in digests:
        html_text = render_digest_page(digest, digests, prefix="../", is_home=False)
        (dist_path / "daily" / f"{digest.day}.html").write_text(html_text, encoding="utf-8", newline="\n")

    if digests:
        home_html = render_digest_page(digests[0], digests, prefix="./", is_home=True)
    else:
        empty_body = (
            '<div class="page-shell"><main class="main-column">'
            '<div class="empty-state"><p class="empty-state-title">尚无已归档日报</p>'
            '<p class="empty-state-desc">首次定时任务完成后将展示每日论文推送。</p></div>'
            "</main></div>"
        )
        home_html = _page_shell("每日 arXiv 精选", "基于 Zotero 兴趣画像的每日论文推送", empty_body, prefix="./", total_days=0)
    (dist_path / "index.html").write_text(home_html, encoding="utf-8", newline="\n")
    return dist_path


def main() -> None:
    parser = argparse.ArgumentParser(description="构建 zotero-arxiv-daily 纯静态站点")
    parser.add_argument("--site-dir", default="site", help="站点源目录（含 daily/ 与 public/）")
    parser.add_argument("--out-dir", default=None, help="静态输出目录（默认 site/dist）")
    args = parser.parse_args()
    out = build_site(args.site_dir, args.out_dir)
    print(f"Static site built: {out}")


if __name__ == "__main__":
    main()
