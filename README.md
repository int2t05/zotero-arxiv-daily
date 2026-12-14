<p align="center">
  <a href="https://int2t05.github.io/zotero-arxiv-daily/" rel="noopener">
 <img width=200px height=200px src="assets/logo.svg" alt="logo"></a>
</p>

<h3 align="center">Zotero-arXiv-Daily</h3>

<p align="center">
  English | <a href="README.zh-CN.md">简体中文</a>
</p>

<div align="center">

  [![Live Site](https://img.shields.io/badge/Live-GitHub%20Pages-a62639?style=flat)](https://int2t05.github.io/zotero-arxiv-daily/)
  [![Status](https://img.shields.io/badge/status-active-success.svg)]()
  [![GitHub Issues](https://img.shields.io/github/issues/int2t05/zotero-arxiv-daily)](https://github.com/int2t05/zotero-arxiv-daily/issues)
  [![License](https://img.shields.io/github/license/int2t05/zotero-arxiv-daily)](LICENSE)

</div>

---

<p align="center">Recommend new arXiv papers of your interest daily according to your Zotero library.</p>

## 🧐 About

*Zotero-arXiv-Daily* finds arXiv papers that may attract you based on the context of your Zotero library and publishes them as a static reader site, with optional email delivery. It runs as a GitHub Actions workflow with **zero cost**, **no installation** and **few configuration**.

## ✨ Features

- All computation runs in the GitHub Actions runner.
- AI-generated paper overviews: problem, method, evidence, and fit with your research context.
- Code-linked papers receive reproducibility clues; a detected code link does not prove that a repository runs.
- Author affiliations, PDF links and code links.
- Papers sorted by relevance to your recent research interest, 100 per day by default.
- Static reader site on GitHub Pages: three-column layout, issue archive, in-issue filter, cross-issue search, Atom feed, dark mode and keyboard navigation.
- Sources: arXiv, bioRxiv, medRxiv, chemRxiv.
- Unwanted Zotero collections can be excluded with glob patterns.

## 📷 Screenshot

![screenshot](./assets/screenshot.png)

## 🚀 Usage

### Quick Start

1. Fork this repo.
![fork](./assets/fork.png)

2. Set the GitHub Action secrets (Settings → Secrets and variables → Actions).
![secrets](./assets/secrets.png)

| Key | Description | Example |
| :--- | :--- | :--- |
| `ZOTERO_ID` | Numeric user ID of your Zotero account, not the username. Find it in [Zotero settings](https://www.zotero.org/settings/security) ([screenshot](https://github.com/TideDra/zotero-arxiv-daily/blob/main/assets/userid.png)). | 12345678 |
| `ZOTERO_KEY` | Zotero API key with read access ([create one](https://www.zotero.org/settings/security)). | AB5tZ877P2j7Sm2Mragq041H |
| `OPENAI_API_KEY` | API key of an OpenAI-compatible LLM endpoint. | sk-xxx |
| `OPENAI_API_BASE` | Base URL of that endpoint. | https://api.siliconflow.cn/v1 |
| `SENDER`, `SENDER_PASSWORD`, `RECEIVER` | SMTP account, its app password and the recipient. Needed only when `executor.send_email` is `true`. | abc@qq.com |

3. Set the public variable `CUSTOM_CONFIG`. GitHub Actions writes it over `config/custom.yaml` at run time.
![vars](./assets/repo_var.png)
![custom_config](./assets/config_var.png)

```yaml
zotero:
  user_id: ${oc.env:ZOTERO_ID}
  api_key: ${oc.env:ZOTERO_KEY}
  include_path: null # Or e.g. ["2026/survey/**", "2026/reading-group/**"]

email:
  sender: ${oc.env:SENDER}
  receiver: ${oc.env:RECEIVER}
  smtp_server: smtp.qq.com
  smtp_port: 465
  sender_password: ${oc.env:SENDER_PASSWORD}

llm:
  api:
    key: ${oc.env:OPENAI_API_KEY}
    base_url: ${oc.env:OPENAI_API_BASE}
  api_mode: chat_completion # Or response to use the Responses API.
  generation_kwargs:
    model: gpt-4o-mini
  language: English
  paper_overview:
    research_context: "Describe the research interests used to judge each paper's fit."

source:
  arxiv:
    category: ["cs.AI", "cs.LG"]
    include_cross_list: false

executor:
  debug: ${oc.env:DEBUG,null}
  source: ['arxiv']
  max_paper_num: 100
```

`${oc.env:XXX,yyy}` reads the environment variable `XXX` and falls back to `yyy`. `config/base.yaml` documents every option (sources, rerankers, email, executor); copy the parts you need into `CUSTOM_CONFIG`.

4. Enable GitHub Pages (Settings → Pages → Source: **GitHub Actions**), then trigger **Daily digest site** manually.
![test](./assets/test.png)

The workflow runs at 22:17 UTC daily; GitHub may delay scheduled runs. arXiv announces no new papers from Friday to Sunday night: on those days the digest falls back to papers announced earlier that were not shown yet, and prints an empty issue only when that backlog is exhausted.

Manual runs accept two inputs:

- `deploy_only`: rebuild and publish the site from the committed `site/daily/*.md` without running the pipeline (use it after changing styles or the icon).
- `refresh_today`: regenerate the overviews of today's existing digest from its stored abstracts, without fetching from arXiv.

### Local running

Requires [uv](https://github.com/astral-sh/uv):

```bash
# export ZOTERO_ID=xxxx ... (the secrets above)
uv run src/zotero_arxiv_daily/main.py
uv run pytest
```

### Static site

`site/daily/YYYY-MM-DD.md` is the only data source of the site. The generator needs nothing but the Python standard library:

```bash
PYTHONPATH=src python3 -m zotero_arxiv_daily.sitegen   # writes site/dist/
```

It emits `index.html` (latest issue), `daily/YYYY-MM-DD.html`, `search.html` with a monthly-sharded title/author/affiliation index, and `feed.xml` (Atom, latest 7 issues). Absolute links default to the GitHub Pages URL derived from the repository; set the repository variable `SITE_URL` to override it, for example for a custom domain.

## 📖 How it works

*Zotero-arXiv-Daily* retrieves selected Zotero papers and newly released candidates, then ranks candidates by weighted abstract similarity. The LLM creates a structured first-pass overview from each abstract: problem, method, evidence, and relation to the configured research context. Papers with a detected code link may receive additional implementation or reproduction clues from available paper text; the repository itself is not executed or validated.

## 📌 Limitations

- The recommendation algorithm is very simple and may not accurately reflect your interest.
- Raising `max_paper_num` increases LLM calls and processing time. Lower it to match your screening time and Actions quota.

## 📃 License

Distributed under the AGPLv3 License. See [LICENSE](LICENSE) for detail.

## ❤️ Acknowledgement

- Originally inspired by [TideDra/zotero-arxiv-daily](https://github.com/TideDra/zotero-arxiv-daily)
- [pyzotero](https://github.com/urschrei/pyzotero)
- [arxiv](https://github.com/lukasschwab/arxiv.py)
- [sentence_transformers](https://github.com/UKPLab/sentence-transformers)
