# -*- coding: utf-8 -*-
"""纯静态站点生成器测试：Markdown 解析、HTML 转义与产物结构。"""
from pathlib import Path

from zotero_arxiv_daily.build_site import build_site, parse_daily_markdown


SAMPLE_MD = """# 每日 arXiv 精选 · 2026-11-23

> 共 1 篇，按 Zotero 兴趣画像相似度排序。

## 1. CoEvoBench: <script>alert(1)</script>

`相似度 4.197` ｜ Alice, Bob ｜ Test Lab

**研究问题**：评估协同进化。

**方法**：构建五域基准。

<details>
<summary>原始摘要</summary>

> Abstract line one.

</details>

[原文](https://arxiv.org/abs/2611.27116v1) ｜ [PDF](https://arxiv.org/pdf/2611.27116v1) ｜ [代码仓库](https://github.com/example/repo)
"""


def test_parse_and_build_site(tmp_path: Path):
    site_dir = tmp_path / "site"
    (site_dir / "daily").mkdir(parents=True)
    (site_dir / "public").mkdir(parents=True)
    (site_dir / "public" / "favicon.svg").write_text("<svg></svg>", encoding="utf-8")
    md_path = site_dir / "daily" / "2026-11-23.md"
    md_path.write_text(SAMPLE_MD, encoding="utf-8")

    digest = parse_daily_markdown(md_path)
    assert digest.day == "2026-11-23"
    assert len(digest.papers) == 1
    assert digest.papers[0].score == "4.197"
    assert digest.papers[0].code_url == "https://github.com/example/repo"

    dist = build_site(site_dir)
    index_html = (dist / "index.html").read_text(encoding="utf-8")
    daily_html = (dist / "daily" / "2026-11-23.html").read_text(encoding="utf-8")
    assert "<script>alert(1)</script>" not in index_html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in index_html
    assert (dist / "assets" / "tokens.css").exists()
    assert (dist / "favicon.svg").exists()
    assert "评估协同进化" in daily_html
