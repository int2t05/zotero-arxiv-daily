# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Zotero-arXiv-Daily recommends new arXiv/bioRxiv/medRxiv/chemRxiv papers based on a user's Zotero library. It computes embedding similarity between new papers and the user's selected library collections, generates structured paper-screening overviews via LLM, and delivers results by email or Markdown site. Designed to run as a GitHub Actions workflow.

## Commands

```bash
# Run the application
uv run src/zotero_arxiv_daily/main.py

# Build the static site from site/daily/*.md into site/dist/ (standard library only)
PYTHONPATH=src python -m zotero_arxiv_daily.sitegen

# Run tests (excludes slow tests by default)
uv run pytest

# Run all tests including slow ones
uv run pytest -m ""

# Run a single test
uv run pytest tests/test_utils.py::TestGlobMatch -v

# Install/sync dependencies
uv sync
```

No linter or formatter is configured.

## Architecture

The app follows a linear pipeline orchestrated by `Executor` (`src/zotero_arxiv_daily/executor.py`):

1. **Fetch Zotero corpus** — retrieves user's library papers via pyzotero API
2. **Filter corpus** — applies `include_path` glob patterns to select relevant collections
3. **Retrieve new papers** — fetches from configured sources (arXiv RSS, bioRxiv/medRxiv REST API, chemRxiv via Crossref REST API)
4. **Rerank** — scores candidates by weighted similarity to corpus (newer Zotero papers weighted higher)
5. **Generate paper overviews + affiliations** — problem, method, evidence, and fit from the abstract; code-linked papers may get additional reproduction clues
6. **Render + deliver** — a Markdown daily digest (`site/daily/YYYY-MM-DD.md`) and, optionally, an HTML email via SMTP

### Plugin Systems

**Retrievers** (`src/zotero_arxiv_daily/retriever/`): Register via `@register_retriever` decorator, discovered by `get_retriever_cls()`. Each retriever implements `_retrieve_raw_papers()` and `convert_to_paper()`.

**Rerankers** (`src/zotero_arxiv_daily/reranker/`): Register via `@register_reranker` decorator, discovered by `get_reranker_cls()`. Two implementations: `local` (sentence-transformers) and `api` (OpenAI-compatible embeddings endpoint).

### Configuration

Uses Hydra + OmegaConf. Config is composed from `config/base.yaml` (defaults) + `config/custom.yaml` (user overrides). Environment variables are interpolated via `${oc.env:VAR_NAME,default}` syntax. Entry point uses `@hydra.main`.

### Data Classes

`Paper`, `PaperOverview`, and `CorpusPaper` in `src/zotero_arxiv_daily/protocol.py`. `Paper.generate_overview` returns structured screening fields from the abstract; code-linked papers may also get reproduction clues from available paper text. `Paper.generate_affiliations` extracts author affiliations.

### Daily digest format

`src/zotero_arxiv_daily/digest.py` owns the Markdown digest format: `render_markdown()` writes it, `parse_daily_markdown()` reads it back, and `load_daily_papers()` restores `Paper` objects for a same-day rebuild. The module imports only the standard library, so the site build never loads LLM dependencies.

### Static site

`src/zotero_arxiv_daily/sitegen/` is a standard-library static site generator (no Node, no third-party packages):

- `builder.py` — orchestration and CLI: `python -m zotero_arxiv_daily.sitegen [--site-dir site] [--out-dir site/dist] [--site-url URL]`
- `render.py` — HTML: three-column reader (archive with rhythm grid, paper stream, stats + score curve + outline) and the search page
- `feed.py` — `feed.xml` (Atom, one entry per day, latest 7 days)
- `search.py` — cross-issue search index, sharded by month under `assets/search/`
- `assets/` — `tokens.css`, `site.css`, `app.js`, `search.js`

The build refuses any `--out-dir` that would delete the site sources. The Pages workflow runs the generator with the runner's `python3` and `PYTHONPATH=src`, so the build job does not install project dependencies.

## Testing

Tests marked `@pytest.mark.slow` require heavy dependencies (e.g., sentence-transformers model download) and are skipped locally by default (`addopts = "-m 'not slow'"` in pyproject.toml). All other tests run with pure Python stubs (no Docker containers needed).

```bash
# Run tests (excludes slow tests)
uv run pytest

# Run all tests including slow ones
uv run pytest -m ""

# Run with coverage
uv run pytest --cov=src/zotero_arxiv_daily --cov-report=term-missing
```

## gstack

Use the `/browse` skill from gstack for all web browsing. Never use `mcp__claude-in-chrome__*` tools.

Available skills: `/office-hours`, `/plan-ceo-review`, `/plan-eng-review`, `/plan-design-review`, `/design-consultation`, `/design-shotgun`, `/design-html`, `/review`, `/ship`, `/land-and-deploy`, `/canary`, `/benchmark`, `/browse`, `/connect-chrome`, `/qa`, `/qa-only`, `/design-review`, `/setup-browser-cookies`, `/setup-deploy`, `/retro`, `/investigate`, `/document-release`, `/codex`, `/cso`, `/autoplan`, `/plan-devex-review`, `/devex-review`, `/careful`, `/freeze`, `/guard`, `/unfreeze`, `/gstack-upgrade`, `/learn`.

If gstack skills aren't working, run `cd .claude/skills/gstack && ./setup` to build the binary and register skills.

## Git Workflow

- PRs should target the default branch `main` unless a task names another integration branch.
- Scheduled digest and Pages workflows use `main`; check the remote history before using the older `dev` branch.
