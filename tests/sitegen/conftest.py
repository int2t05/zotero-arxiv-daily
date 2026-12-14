"""站点生成器测试夹具：临时站点目录与解析后的日报。"""

from pathlib import Path

import pytest

from zotero_arxiv_daily.digest import DailyDigest, parse_daily_markdown


@pytest.fixture()
def write_site(tmp_path: Path):
    """返回一个函数：把 {文件名: Markdown} 写进临时 site/daily/ 并返回 site 目录。"""

    def make(files: dict[str, str]) -> Path:
        site = tmp_path / "site"
        (site / "daily").mkdir(parents=True)
        (site / "public").mkdir()
        (site / "public" / "favicon.svg").write_text("<svg></svg>", encoding="utf-8")
        for name, text in files.items():
            (site / "daily" / name).write_text(text, encoding="utf-8")
        return site

    return make


@pytest.fixture()
def make_digest(tmp_path: Path):
    """返回一个函数：把单日 Markdown 写成文件并解析成 DailyDigest。"""

    def make(day: str, text: str) -> DailyDigest:
        path = tmp_path / f"{day}.md"
        path.write_text(text, encoding="utf-8")
        return parse_daily_markdown(path)

    return make
