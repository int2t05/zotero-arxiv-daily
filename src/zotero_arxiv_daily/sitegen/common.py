# -*- coding: utf-8 -*-
"""站点生成器共用的小工具：文本转义、链接安全检查与展示文本。"""
from __future__ import annotations

import html
from urllib.parse import urlparse

SITE_NAME = "每日 arXiv 精选"
SITE_DESCRIPTION = "基于 Zotero 兴趣画像的每日论文推送"
DEFAULT_SITE_URL = "https://int2t05.github.io/zotero-arxiv-daily/"
WEEKDAYS = ("周一", "周二", "周三", "周四", "周五", "周六", "周日")


def esc(value: object) -> str:
    """转义写入 HTML 或 XML 的文本和属性值。"""
    return html.escape(str(value), quote=True)


def safe_url(url: str | None) -> str | None:
    """只放行 http(s) 链接，丢弃其他协议和空值。"""
    if not url:
        return None
    parsed = urlparse(url.strip())
    if parsed.scheme in {"http", "https"} and parsed.netloc:
        return parsed.geturl()
    return None


def score_text(score: float | None) -> str:
    """相似度的展示文本；无分数时显示占位符。"""
    return f"{score:.3f}" if score is not None else "-"


def normalize_site_url(site_url: str | None) -> str:
    """校验站点根地址并统一为带结尾斜杠的形式。"""
    candidate = (site_url or "").strip()
    parsed = urlparse(candidate)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return DEFAULT_SITE_URL
    return candidate.rstrip("/") + "/"
