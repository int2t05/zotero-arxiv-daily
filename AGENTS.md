# AGENTS.md — zotero-arxiv-daily

从 Zotero 文献库匹配并推荐 arXiv / bioRxiv / medRxiv / chemRxiv 新论文，生成结构化 LLM 速览、Markdown 日报、纯标准库静态站点与可选邮件推送。

## 关键目录与入口

- `src/zotero_arxiv_daily/main.py` — 管线 CLI 入口
- `src/zotero_arxiv_daily/executor.py` — 线性执行编排（抓取 → 过滤 → 检索 → 重排 → 速览 → 写日报/邮件）
- `src/zotero_arxiv_daily/digest.py` — 日报 Markdown 渲染与解析（顶层仅导入标准库）
- `src/zotero_arxiv_daily/protocol.py` — `Paper`、`PaperOverview`、`CorpusPaper` 数据契约
- `src/zotero_arxiv_daily/retriever/` — 检索器（`@register_retriever`）
- `src/zotero_arxiv_daily/reranker/` — 重排器（`@register_reranker`）
- `src/zotero_arxiv_daily/sitegen/` — **纯标准库**静态站点生成器（`PYTHONPATH=src python3 -m zotero_arxiv_daily.sitegen`）
- `config/` — Hydra + OmegaConf 配置（`base.yaml`、`custom.yaml`、`default.yaml`）
- `tests/` — pytest 单元测试（默认排除 `@pytest.mark.slow`）
- `.github/workflows/` — 既有 `ci.yml`、`test.yml`、`main.yml`、`keep-alive.yml`、`llm-check.yml`（**不要破坏既有 workflows**）及新增 `deep-module-audit.yml`

## 协作与核心约束

- **分支与 PR**：PR 统一以 `main` 为目标分支，严禁直推 `main`。定时日报与 Pages 部署工作流均运行在 `main`。
- **隐私与安全**：严禁读取、打印或提交任何 `.env`、API Key、Zotero 凭据或 Cookie。
- **arXiv 查询禁忌**：**不要使用 `submittedDate:[X TO Y]`**，以免触发 arXiv 检索空结果或异常。
- **空窗日补位**：arXiv 周五至周日晚无新论文发布，需保留空窗日自动补位机制（`main.yml` 中的空日占位与检索回退逻辑）。
- **配置覆写**：CI 中 `CUSTOM_CONFIG` 仓库变量会覆写 `config/custom.yaml`，提交前不要把本地调试配置覆盖进 `config/custom.yaml`。
- **纯标准库 `sitegen`**：`sitegen/` 及 `digest.py` 顶层导入必须保持纯 Python 标准库，确保 Pages 构建作业无需安装 `torch` 等重型依赖。
- **测试平台差异**：Windows 本地有 2 个 `_run_with_hard_timeout` 用例因 `multiprocessing` spawn 机制超时，属于已知平台差异；验证结果以 **Linux CI**（`uv run pytest -m ""`）为准。
- **PR 规范**：按 `.github/pull_request_template.md` 填写 `Summary`、`Evidence`、`Code Review（PR 前必审）` 与 `Merge Danger`，并附 `Closes #<id>`。

## 本地验证命令

```bash
uv run pytest                                         # 快速单测（跳过 slow）
uv run pytest -m ""                                   # 全量测试（Linux CI 标准）
PYTHONPATH=src python3 -m zotero_arxiv_daily.sitegen  # 构建 site/dist/（纯标准库）
```

## 索引

- 编码规范：[CODING_STANDARDS.md](./CODING_STANDARDS.md)
- PR 模板：[.github/pull_request_template.md](./.github/pull_request_template.md)
- 既有说明：[CLAUDE.md](./CLAUDE.md)
