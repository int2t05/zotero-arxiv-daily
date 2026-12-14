# -*- coding: utf-8 -*-
"""Atom 订阅源：每个条目是一天的论文清单，读者每天只多一条未读。"""
from __future__ import annotations

from datetime import datetime, timezone

from ..digest import DailyDigest
from .common import SITE_DESCRIPTION, SITE_NAME, esc, score_text

FEED_DAYS = 7


def _entry_content(digest: DailyDigest) -> str:
    """条目正文：论文清单的 HTML（外层由 Atom 的 type="html" 再转义一次）。"""
    if not digest.papers:
        return f"<p>{esc(digest.note or '本期无新增匹配论文。')}</p>"
    items = []
    for paper in digest.papers:
        title = (
            f'<a href="{esc(paper.url)}">{esc(paper.title)}</a>'
            if paper.url
            else esc(paper.title)
        )
        meta = " · ".join(
            part
            for part in (", ".join(paper.authors), "; ".join(paper.affiliations))
            if part
        )
        fields = "".join(
            f"<br><b>{esc(label)}：</b>{esc(value)}" for label, value in paper.fields
        )
        items.append(
            f"<li>{title}<br><small>{esc(meta)} · 相似度 {esc(score_text(paper.score))}</small>{fields}</li>"
        )
    return f"<ol>{''.join(items)}</ol>"


def render_atom_feed(digests: list[DailyDigest], site_url: str) -> str:
    """生成 feed.xml；只收录最近 FEED_DAYS 期，避免订阅源无限增长。"""
    selected = digests[:FEED_DAYS]
    if selected:
        updated = f"{selected[0].day}T00:00:00Z"
    else:
        updated = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    entries = []
    for digest in selected:
        page_url = f"{site_url}daily/{digest.day}.html"
        summary = digest.note or f"共 {len(digest.papers)} 篇，按 Zotero 兴趣画像相似度排序。"
        entries.append(
            f"""  <entry>
    <title>{esc(f"{digest.day} · {len(digest.papers)} 篇")}</title>
    <id>{esc(page_url)}</id>
    <link rel="alternate" type="text/html" href="{esc(page_url)}"/>
    <updated>{digest.day}T00:00:00Z</updated>
    <summary type="text">{esc(summary)}</summary>
    <content type="html">{esc(_entry_content(digest))}</content>
  </entry>"""
        )
    entries_xml = "\n".join(entries)
    return f"""<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>{esc(SITE_NAME)}</title>
  <subtitle>{esc(SITE_DESCRIPTION)}</subtitle>
  <id>{esc(site_url)}</id>
  <link rel="self" type="application/atom+xml" href="{esc(site_url + 'feed.xml')}"/>
  <link rel="alternate" type="text/html" href="{esc(site_url)}"/>
  <updated>{updated}</updated>
  <author><name>Zotero arXiv Daily</name></author>
  <generator>zotero-arxiv-daily</generator>
{entries_xml}
</feed>
"""
