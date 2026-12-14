# -*- coding: utf-8 -*-
"""纯标准库静态站点生成器：把 site/daily/*.md 渲染为 HTML、全站检索索引与 Atom 订阅源。

用法：`python -m zotero_arxiv_daily.sitegen [--site-dir site] [--out-dir site/dist]`
"""
from .builder import build_site, load_digests

__all__ = ["build_site", "load_digests"]
