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

<p align="center">根据你的 Zotero 文献库兴趣画像，每日自动推荐并总结最新的 arXiv / bioRxiv / medRxiv / chemRxiv 论文，并发布为纯静态网页与邮件日报。</p>

## 特性

- **零服务器运行**：通过 GitHub Actions 定时运行，并在 GitHub Pages 上发布三栏阅读站（归档与更新节奏、论文流、统计与大纲）。
- **阅读站功能**：本期关键词与“仅看含代码”筛选、跨期全站检索、Atom 订阅（`feed.xml`）、深浅主题、键盘导航（J/K 逐篇，`/` 筛选）。
- **AI 论文速览**：针对每篇论文生成问题背景、核心方法、证据要点与研究契合度分析。
- **多学科源支持**：支持 `arxiv`、`biorxiv`、`medrxiv`、`chemrxiv`。
- **代码链接线索**：自动提取论文附带的代码仓库线索并标注可用边界。
- **相关性排序**：结合 Zotero 文献库与检索重排器按相关性排序，默认每日最多输出 100 篇。

## 快速开始

1. 在仓库 **Settings -> Secrets and variables -> Actions** 中配置以下 Secrets：
   - `ZOTERO_ID`：Zotero 数字用户 ID
   - `ZOTERO_KEY`：具备只读权限的 Zotero API Key
   - `OPENAI_API_KEY` / `OPENAI_API_BASE`：兼容 OpenAI 协议的 LLM 接口密钥与地址
   - `SENDER` / `SENDER_PASSWORD` / `RECEIVER`（可选，用于邮件推送）
2. 在 Actions Variables 中配置 `CUSTOM_CONFIG`（详见英文版 [README.md](README.md) 中的完整 YAML 示例）。
3. 在 **Settings -> Pages** 中启用 **GitHub Actions** 部署，手动触发一次 `Daily digest site` 即可上线。

### 本地运行

```bash
cd zotero-arxiv-daily
uv run main.py
```

### 本地构建站点

站点生成器只用标准库，无需安装项目依赖：

```bash
cd zotero-arxiv-daily
PYTHONPATH=src python3 -m zotero_arxiv_daily.sitegen   # 输出到 site/dist/
```

产物包括 `index.html`（最新一期）、`daily/YYYY-MM-DD.html`、`search.html` 与按月分片的检索索引、`feed.xml`（最近 7 期）。绝对链接默认取仓库对应的 GitHub Pages 地址，可用仓库变量 `SITE_URL` 覆盖。

### 同日重建

在 Actions 中手动触发 **Daily digest site** 并勾选 `refresh_today`，会基于当日已有的 `site/daily/YYYY-MM-DD.md` 重新生成速览与静态页，不重复抓取上游 arXiv。

## 许可与致谢

- 基于 [AGPL-3.0](LICENSE) 协议开源。
- 致谢原项目 [TideDra/zotero-arxiv-daily](https://github.com/TideDra/zotero-arxiv-daily)、[pyzotero](https://github.com/urschrei/pyzotero)、[arxiv](https://github.com/lukasschwab/arxiv.py) 与 [sentence_transformers](https://github.com/UKPLab/sentence-transformers)。
