<p align="center">
  <a href="https://int2t05.github.io/zotero-arxiv-daily/" rel="noopener">
 <img width="200px" height="200px" src="assets/logo.svg" alt="logo"></a>
</p>

<h3 align="center">Zotero-arXiv-Daily</h3>

<p align="center">
  <a href="README.md">English</a> | 简体中文
</p>

<div align="center">

  [![Live Site](https://img.shields.io/badge/Live-GitHub%20Pages-a62639?style=flat)](https://int2t05.github.io/zotero-arxiv-daily/)
  [![Status](https://img.shields.io/badge/status-active-success.svg)]()
  [![GitHub Issues](https://img.shields.io/github/issues/int2t05/zotero-arxiv-daily)](https://github.com/int2t05/zotero-arxiv-daily/issues)
  [![License](https://img.shields.io/github/license/int2t05/zotero-arxiv-daily)](LICENSE)

</div>

---

<p align="center">根据你的 Zotero 文献库兴趣画像，每日自动推荐并总结最新的 arXiv / bioRxiv / medRxiv / chemRxiv 论文，发布为纯静态网页，可选邮件推送。</p>

## 特性

- **零服务器运行**：GitHub Actions 定时运行，GitHub Pages 发布三栏阅读站（归档与更新节奏、论文流、统计与大纲）。
- **阅读站功能**：本期关键词与“仅看含代码”筛选、跨期全站检索、Atom 订阅（`feed.xml`）、深浅主题、键盘导航（`J`/`K` 逐篇，`/` 筛选）。
- **AI 论文速览**：每篇生成研究问题、方法、结果与证据、方向关联；附代码的论文另有复现线索。
- **多来源**：arXiv、bioRxiv、medRxiv、chemRxiv；按与 Zotero 文献库的相似度排序，默认每日最多 100 篇。

## 快速开始

1. 在仓库 **Settings → Secrets and variables → Actions** 配置 Secrets：`ZOTERO_ID`、`ZOTERO_KEY`、`OPENAI_API_KEY`、`OPENAI_API_BASE`；启用邮件时另需 `SENDER`、`SENDER_PASSWORD`、`RECEIVER`。
2. 配置 Actions 变量 `CUSTOM_CONFIG`（运行时覆写 `config/custom.yaml`；全部选项见 `config/base.yaml`，完整示例见英文版 [README.md](README.md)）。
3. 在 **Settings → Pages** 把 Source 设为 **GitHub Actions**，手动触发一次 `Daily digest site` 即可上线。

手动触发的两个选项：`deploy_only` 只重建并发布站点、不跑管线；`refresh_today` 基于当天已存日报重新生成速览，不抓取 arXiv。

## 本地运行

```bash
uv run src/zotero_arxiv_daily/main.py   # 需先导出上面的环境变量
uv run pytest
```

## 本地构建站点

`site/daily/YYYY-MM-DD.md` 是站点的唯一数据源。生成器只用标准库，无需安装项目依赖：

```bash
PYTHONPATH=src python3 -m zotero_arxiv_daily.sitegen   # 输出到 site/dist/
```

产物：`index.html`（最新一期）、`daily/YYYY-MM-DD.html`、`search.html` 与按月分片的检索索引、`feed.xml`（最近 7 期）。绝对链接默认取仓库对应的 GitHub Pages 地址，可用仓库变量 `SITE_URL` 覆盖。

## 许可与致谢

- 基于 [AGPL-3.0](LICENSE) 协议开源。
- 致谢原项目 [TideDra/zotero-arxiv-daily](https://github.com/TideDra/zotero-arxiv-daily)、[pyzotero](https://github.com/urschrei/pyzotero)、[arxiv](https://github.com/lukasschwab/arxiv.py) 与 [sentence_transformers](https://github.com/UKPLab/sentence-transformers)。
