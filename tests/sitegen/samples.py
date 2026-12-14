"""站点生成器测试共用的日报样例。"""

DAY_TWO = """# 每日 arXiv 精选 · 2026-12-02

> 共 2 篇，按 Zotero 兴趣画像相似度排序。

## 1. First <script>alert(1)</script> paper

`相似度 4.348` ｜ Bo Zheng ｜ Alibaba Group; CASIA

**研究问题**：问题一。

**方法**：方法一。

**结果与证据**：证据一。

**方向关联**：关联一。

<details>
<summary>原始摘要</summary>

> Abstract one.

</details>

[原文](https://arxiv.org/abs/2612.10949v1) ｜ [PDF](https://arxiv.org/pdf/2612.10949v1) ｜ [代码仓库](https://github.com/example/repo)

## 2. Second paper

`相似度 3.500` ｜ Alice, Bob

**研究问题**：问题二。

**代码复现线索**：线索二。

<details>
<summary>原始摘要</summary>

> Abstract two.

</details>

[原文](https://arxiv.org/abs/2612.10892v1) ｜ [代码仓库](https://github.com/example/two)
"""

DAY_ONE = """# 每日 arXiv 精选 · 2026-12-01

> 共 1 篇，按 Zotero 兴趣画像相似度排序。

## 1. Older paper

`相似度 3.100` ｜ Carol

**研究问题**：问题。

<details>
<summary>原始摘要</summary>

> Abstract.

</details>

[原文](https://arxiv.org/abs/2612.00001v1)
"""

EMPTY_DAY = """# 每日 arXiv 精选 · 2026-11-30

> 今日无匹配的新论文（或数据源暂不可用）。
"""

EXPLAINED_EMPTY_DAY = """# 每日 arXiv 精选 · 2026-11-29

> 当日因仓库迁移未执行采集。
"""

UNSAFE_LINK_DAY = """# 每日 arXiv 精选 · 2026-11-28

> 共 1 篇。

## 1. Paper with an unsafe link

`相似度 3.000` ｜ Dave

**研究问题**：问题。

[原文](javascript:alert(1)) ｜ [PDF](data:text/html,<script>alert(1)</script>)
"""

DOI_DAY = """# 每日 arXiv 精选 · 2026-11-27

> 共 1 篇。

## 1. A bioRxiv preprint

`相似度 3.200` ｜ Erin

**研究问题**：问题。

[原文](https://www.biorxiv.org/content/10.1101/2026.11.04.123456v1.full.pdf)
"""
