# CODING_STANDARDS.md — zotero-arxiv-daily

## 架构边界

- **纯标准库隔离**：`src/zotero_arxiv_daily/sitegen/` 全模块及 `src/zotero_arxiv_daily/digest.py` 顶层只能导入 Python 标准库（重量级类型如 `Paper` 采用延迟导入）。修改 `sitegen` 后必须验证无需安装项目依赖即可运行。
- **注册表扩展**：新增检索器使用 `@register_retriever` 并实现 `_retrieve_raw_papers()` / `convert_to_paper()`；新增重排器使用 `@register_reranker`。
- **配置分层**：遵循 Hydra + OmegaConf 规范（`config/base.yaml` + `config/custom.yaml`），环境变量通过 `${oc.env:VAR,default}` 读取。留意 CI 会通过 `CUSTOM_CONFIG` 仓库变量覆写 `config/custom.yaml`。
- **工作流保护**：不要随意修改或破坏既有 `.github/workflows/ci.yml`、`test.yml` 与 `main.yml`。

## 检索与日报不变量

- **禁用 `submittedDate:[X TO Y]`**：arXiv 检索逻辑不得引入 `submittedDate:[X TO Y]` 区间语法。
- **空窗日补位**：保留 arXiv 周五至周日晚空窗日的自动补位与空日占位日报逻辑，确保每日构建与静态站点时间线连续。
- **输出目录安全**：`sitegen` 构建必须拒绝会覆盖/删除源目录的 `--out-dir`。

## 测试与安全

- **stub 优先**：非 `slow` 测试仅依赖纯 Python stub；重型依赖测试标注 `@pytest.mark.slow`。
- **Windows 已知超时**：Windows 上 2 个 `_run_with_hard_timeout` `multiprocessing` 超时用例以 Linux CI 为准，不要为了迁就 Windows spawn 而削弱硬超时语义。
- **凭据隔离**：严禁在代码、测试、PR 描述或日志中打印 `ZOTERO_ID`、`ZOTERO_KEY`、`OPENAI_API_KEY`、`SENDER_PASSWORD` 等敏感信息。
