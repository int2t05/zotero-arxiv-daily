## Summary

- 简述本次改动的目的与核心变化。
- 关联 Issue：`Closes #<id>`（如无则删除或标注原因）。

## Evidence

- 本地/CI 验证命令与结果：
  - [ ] `uv run pytest`（如遇 Windows 2 个 `_run_with_hard_timeout` 已知超时，请如实记录并以 Linux CI 为准）
  - [ ] Linux CI `ci.yml`（`uv run pytest -m ""`）通过
  - [ ] 涉及 `sitegen/` 或 `digest.py` 时，已验证 `PYTHONPATH=src python3 -m zotero_arxiv_daily.sitegen`

## Code Review（PR 前必审）

- [ ] Standards 轴：符合 [CODING_STANDARDS.md](../../CODING_STANDARDS.md) 与 [AGENTS.md](../../AGENTS.md)
- [ ] Spec 轴：与关联 Issue 一致，未破坏既有 `ci.yml` / `test.yml` / `main.yml`
- [ ] 约束检查：未使用 `submittedDate:[X TO Y]`、保留 arXiv 周五至周日晚空窗日补位、保持 `sitegen` 纯标准库
- [ ] 安全检查：未提交 `.env`、密钥或被本地覆写的 `config/custom.yaml`

> 审查结论：（合并前填写）

## Merge Danger

- **风险等级**：`低 / 中 / 高`（简述是否影响每日定时日报、Pages 部署或 `CUSTOM_CONFIG` 契约及回滚方式）。
