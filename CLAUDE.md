# CLAUDE.md

Guidance for Claude Code (claude.ai/code) in this repository.

## Overview

Recommends new arXiv/bioRxiv/medRxiv/chemRxiv papers from a Zotero library: embedding similarity between new papers and the selected collections, structured LLM overviews, delivered as a Markdown daily digest, a static site and optionally email. Runs as a GitHub Actions workflow.

## Commands

```bash
uv run src/zotero_arxiv_daily/main.py                 # run the pipeline
uv run pytest                                         # tests, slow ones deselected
uv run pytest -m ""                                   # all tests
PYTHONPATH=src python -m zotero_arxiv_daily.sitegen   # build site/dist/ (standard library only)
```

No linter or formatter is configured.

## Architecture

`Executor` (`src/zotero_arxiv_daily/executor.py`) runs a linear pipeline:

1. Fetch the Zotero corpus (pyzotero).
2. Filter it with the `include_path` / `ignore_path` glob patterns.
3. Retrieve new papers (arXiv RSS with API fallback, bioRxiv/medRxiv REST, chemRxiv via Crossref).
4. Rerank by similarity to the corpus, newer Zotero papers weighted higher.
5. Generate overviews (problem, method, evidence, fit; reproduction clues for code-linked papers) and affiliations with the LLM.
6. Write `site/daily/YYYY-MM-DD.md` and, optionally, send an HTML email.

- **Retrievers** (`retriever/`): register with `@register_retriever`; implement `_retrieve_raw_papers()` and `convert_to_paper()`.
- **Rerankers** (`reranker/`): register with `@register_reranker`; `local` (sentence-transformers) and `api` (OpenAI-compatible embeddings).
- **Configuration**: Hydra + OmegaConf, `config/base.yaml` + `config/custom.yaml` (CI overwrites the latter from the `CUSTOM_CONFIG` variable); environment via `${oc.env:VAR,default}`.
- **Data classes**: `Paper`, `PaperOverview`, `CorpusPaper` in `protocol.py`.

### Daily digest format

`digest.py` owns the Markdown digest: `render_markdown()` writes it, `parse_daily_markdown()` reads it back, `load_daily_papers()` restores `Paper` objects for a same-day rebuild. It imports only the standard library (the `Paper` import is deferred), so the site build loads no LLM dependencies.

### Static site

`sitegen/` is a standard-library generator: `builder.py` (orchestration, CLI), `render.py` (HTML), `feed.py` (`feed.xml`, latest 7 issues), `search.py` (monthly-sharded search index), `assets/` (CSS and JS). The build refuses an `--out-dir` that would delete the site sources. The Pages build job runs it with the runner's `python3` and `PYTHONPATH=src`, without installing project dependencies.

## Testing

Tests marked `@pytest.mark.slow` need heavy dependencies and are skipped by default (`addopts = "-m 'not slow'"` in pyproject.toml); everything else runs on pure Python stubs. On Windows two `_run_with_hard_timeout` cases fail because of multiprocessing spawn; rely on the Linux CI.

## Git workflow

PRs target `main`. The scheduled digest and Pages workflows use `main`.
