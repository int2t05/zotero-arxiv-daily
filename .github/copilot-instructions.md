# Copilot Instructions

## Project Overview

Zotero-arXiv-Daily recommends new papers from arXiv/bioRxiv/medRxiv/chemRxiv based on a Zotero library. It ranks candidates by embedding similarity to the selected Zotero collections, generates structured LLM overviews, writes `site/daily/YYYY-MM-DD.md`, and publishes a pure-static reader site (plus optional email). Runs as a GitHub Actions workflow.

## Commands

```bash
uv sync
uv run src/zotero_arxiv_daily/main.py                 # run the pipeline
uv run pytest                                         # tests, slow tests excluded by default
uv run pytest -m ""                                   # all tests
PYTHONPATH=src python -m zotero_arxiv_daily.sitegen   # build site/dist/ with standard library only
```

No linter or formatter is configured.

## Architecture

`Executor` (`src/zotero_arxiv_daily/executor.py`) runs a linear pipeline:

1. Fetch the Zotero corpus (pyzotero) and filter with `include_path` / `ignore_path` globs.
2. Retrieve new papers (arXiv RSS with API fallback, bioRxiv/medRxiv REST, chemRxiv via Crossref).
3. Rerank by weighted similarity to the corpus.
4. Generate overviews and affiliations with an OpenAI-compatible LLM API.
5. Write the Markdown digest (`digest.py` owns the format) and optionally send email.

- **Retrievers** (`retriever/`): register with `@register_retriever`; implement `_retrieve_raw_papers()` and `convert_to_paper()`.
- **Rerankers** (`reranker/`): register with `@register_reranker`; `local` (sentence-transformers) and `api` (OpenAI-compatible embeddings).
- **Configuration**: Hydra + OmegaConf; `config/base.yaml` + `config/custom.yaml`, with `${oc.env:VAR,default}` interpolation. CI overwrites `custom.yaml` from the `CUSTOM_CONFIG` variable.
- **Static site**: `sitegen/` uses only the standard library; `builder.py` orchestrates, `render.py` renders HTML, `feed.py` writes `feed.xml`, `search.py` builds the monthly-sharded search index.
- **Data classes**: `Paper`, `PaperOverview`, `CorpusPaper` in `protocol.py`.

## Testing Conventions

- Tests use pytest monkeypatch + `SimpleNamespace` stubs, not `unittest.mock`.
- Tests marked `@pytest.mark.slow` require heavy dependencies and are excluded by default (`addopts = "-m 'not slow'"` in `pyproject.toml`).
- On Windows two `_run_with_hard_timeout` multiprocessing cases fail because of spawn; rely on Linux CI.
- Ignore `config/custom.yaml` when running tests locally if it would pick up real credentials.

## Coding Conventions

- `loguru.logger` for logging; modern Python type hints; module-level `UPPER_SNAKE_CASE` constants; private helpers prefixed with `_`.
- Errors degrade gracefully with logging and fallbacks.
- Components receive `DictConfig` at init and store it as `self.config`.

## Git Workflow

- PRs and scheduled workflows target `main`.
