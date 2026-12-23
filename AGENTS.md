# AGENTS.md — zotero-arxiv-daily

从 Zotero 文献库匹配并推荐 arXiv / bioRxiv / medRxiv / chemRxiv 新论文，生成结构化 LLM 速览、Markdown 日报与纯标准库静态站点。跨仓库协作、PR 与审查规范见 `../AGENTS.md`、[CODING_STANDARDS.md](./CODING_STANDARDS.md) 与 [CLAUDE.md](./CLAUDE.md)。

## 关键目录与入口

- `src/zotero_arxiv_daily/` — `main.py`、`executor.py`、`digest.py`（顶层仅标准库）、`protocol.py`、`retriever/`、`reranker/`、`sitegen/`（纯标准库）
- `config/` — Hydra + OmegaConf 配置（CI 中 `CUSTOM_CONFIG` 仓库变量会覆写 `config/custom.yaml`）
- `tests/` — `pytest` 单元测试（默认跳过 `@pytest.mark.slow`）
- `.github/workflows/` — `ci.yml`、`test.yml`、`main.yml`、`keep-alive.yml`、`llm-check.yml`、`deep-module-audit.yml`

## 本仓硬约束

- **arXiv 查询禁忌**：不要使用 `submittedDate:[X TO Y]`（服务端恒返回 0）；保留周五至周日晚空窗日自动补位机制。
- **配置覆写**：不要把本地调试配置覆盖进 `config/custom.yaml`。
- **纯标准库 `sitegen`**：`sitegen/` 及 `digest.py` 顶层导入必须保持纯 Python 标准库，确保 Pages 构建无需 `torch`。
- **平台差异**：Windows 本地 2 个 `_run_with_hard_timeout` 用例因 `multiprocessing` spawn 超时属已知差异，以 Linux CI（`uv run pytest -m ""`）为准。

## 验证命令

```bash
uv run pytest
uv run pytest -m ""                                   # Linux CI 标准
PYTHONPATH=src python3 -m zotero_arxiv_daily.sitegen
```
