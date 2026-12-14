# -*- coding: utf-8 -*-
"""全站检索索引：按月分片，只收录标题、作者与机构。

速览正文体积大且只在本期筛选时有用，不进跨期索引；每片控制在几百 KB 内，
检索页按清单并行加载，索引随归档按月增长而不膨胀成单文件。
"""
from __future__ import annotations

from ..digest import DailyDigest
from .common import score_text


def build_search_index(digests: list[DailyDigest]) -> tuple[dict, dict[str, dict]]:
    """返回（清单, {月份: 分片}）。

    清单形如 {"months": ["2026-12", ...], "papers": 3100}；
    分片里的每篇论文是数组 [日期, 名次, 标题, 作者, 机构, 相似度, 是否含代码]。
    """
    shards: dict[str, list[list]] = {}
    total = 0
    for digest in digests:
        papers = shards.setdefault(digest.day[:7], [])
        for paper in digest.papers:
            papers.append(
                [
                    digest.day,
                    paper.rank,
                    paper.title,
                    ", ".join(paper.authors),
                    "; ".join(paper.affiliations),
                    score_text(paper.score),
                    1 if paper.code_url else 0,
                ]
            )
            total += 1
    manifest = {"months": list(shards), "papers": total}
    return manifest, {month: {"month": month, "papers": papers} for month, papers in shards.items()}
