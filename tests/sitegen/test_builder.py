"""构建编排：产物结构、首页复用、转义与输出目录保护。"""

import json
import re
from pathlib import Path
from xml.etree import ElementTree

import pytest

from zotero_arxiv_daily.sitegen import build_site, load_digests
from tests.sitegen.samples import DAY_ONE, DAY_TWO, UNSAFE_LINK_DAY

SITE_URL = "https://example.com/zad/"
REPO_ROOT = Path(__file__).resolve().parents[2]


def test_build_site_writes_every_output(write_site):
    site = write_site({"2026-12-02.md": DAY_TWO, "2026-12-01.md": DAY_ONE})

    dist = build_site(site, site_url=SITE_URL)

    assert dist == site / "dist"
    for relative in (
        "index.html",
        "search.html",
        "feed.xml",
        "favicon.svg",
        ".nojekyll",
        "daily/2026-12-02.html",
        "daily/2026-12-01.html",
        "assets/tokens.css",
        "assets/site.css",
        "assets/app.js",
        "assets/search.js",
        "assets/search/2026-12.json",
    ):
        assert (dist / relative).is_file(), relative
    assert not (dist / "assets" / "search" / "2026-11.json").exists()
    ElementTree.fromstring((dist / "feed.xml").read_text(encoding="utf-8"))


def test_home_reuses_the_latest_digest(write_site):
    site = write_site({"2026-12-02.md": DAY_TWO, "2026-12-01.md": DAY_ONE})

    dist = build_site(site, site_url=SITE_URL)

    index = (dist / "index.html").read_text(encoding="utf-8")
    daily = (dist / "daily" / "2026-12-02.html").read_text(encoding="utf-8")
    assert "最新推送" in index
    assert '<link rel="canonical" href="https://example.com/zad/">' in index
    assert '<link rel="canonical" href="https://example.com/zad/daily/2026-12-02.html">' in daily
    assert 'href="./daily/2026-12-01.html"' in index
    assert 'href="../daily/2026-12-01.html"' in daily
    assert 'href="./search.html"' in index
    assert 'href="../search.html"' in daily


def test_build_site_escapes_remote_text_and_drops_unsafe_links(write_site):
    site = write_site({"2026-12-02.md": DAY_TWO, "2026-11-28.md": UNSAFE_LINK_DAY})

    dist = build_site(site, site_url=SITE_URL)

    index = (dist / "index.html").read_text(encoding="utf-8")
    assert "<script>alert(1)</script>" not in index
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in index
    for page in ("index.html", "daily/2026-11-28.html"):
        html = (dist / page).read_text(encoding="utf-8")
        assert "javascript:" not in html
        assert "data:text/html" not in html


def test_search_page_embeds_the_manifest(write_site):
    site = write_site({"2026-12-02.md": DAY_TWO, "2026-12-01.md": DAY_ONE})

    dist = build_site(site, site_url=SITE_URL)

    search = (dist / "search.html").read_text(encoding="utf-8")
    manifest = re.search(
        r'<script type="application/json" id="search-manifest">(.*?)</script>', search, re.DOTALL
    ).group(1)
    assert json.loads(manifest) == {"months": ["2026-12"], "papers": 3}
    assert 'src="./assets/search.js"' in search
    shard = json.loads((dist / "assets" / "search" / "2026-12.json").read_text(encoding="utf-8"))
    assert [row[1] for row in shard["papers"]] == [1, 2, 1]


def test_build_site_ignores_files_that_are_not_dated_digests(write_site):
    site = write_site({"README.md": "# Not a digest\n", "2026-12-02.md": DAY_TWO})

    dist = build_site(site, site_url=SITE_URL)

    assert (dist / "daily" / "2026-12-02.html").is_file()
    assert [path.name for path in (dist / "daily").iterdir()] == ["2026-12-02.html"]


def test_build_site_without_digests(write_site):
    site = write_site({})

    dist = build_site(site, site_url=SITE_URL)

    assert "尚无已归档日报" in (dist / "index.html").read_text(encoding="utf-8")
    assert list((dist / "daily").iterdir()) == []
    assert list((dist / "assets" / "search").iterdir()) == []


def test_build_site_falls_back_to_the_default_url(write_site):
    site = write_site({"2026-12-02.md": DAY_TWO})

    dist = build_site(site, site_url="not a url")

    assert '<link rel="canonical" href="https://int2t05.github.io/zotero-arxiv-daily/">' in (
        dist / "index.html"
    ).read_text(encoding="utf-8")


def test_build_site_refuses_to_clear_source_directories(write_site, tmp_path):
    site = write_site({"2026-12-02.md": DAY_TWO})

    for out_dir in (site, site / "daily", site / "public", tmp_path):
        with pytest.raises(ValueError):
            build_site(site, out_dir=out_dir)

    assert (site / "daily" / "2026-12-02.md").is_file()


def test_build_site_replaces_stale_output(write_site):
    site = write_site({"2026-12-02.md": DAY_TWO})
    stale = site / "dist" / "daily" / "2026-01-01.html"
    stale.parent.mkdir(parents=True)
    stale.write_text("stale", encoding="utf-8")

    dist = build_site(site, site_url=SITE_URL)

    assert not stale.exists()
    assert (dist / "daily" / "2026-12-02.html").is_file()


def test_real_archive_builds_completely(tmp_path):
    daily_dir = REPO_ROOT / "site" / "daily"
    digests = load_digests(daily_dir)
    if not digests:
        pytest.skip("no archived digests in this checkout")

    dist = build_site(REPO_ROOT / "site", out_dir=tmp_path / "dist", site_url=SITE_URL)

    # 目录遍历顺序取决于文件系统，比较前先排序
    assert sorted(path.name for path in (dist / "daily").iterdir()) == sorted(
        f"{digest.day}.html" for digest in digests
    )
    search = (dist / "search.html").read_text(encoding="utf-8")
    manifest = json.loads(
        re.search(r'<script type="application/json" id="search-manifest">(.*?)</script>', search, re.DOTALL).group(1)
    )
    assert manifest["papers"] == sum(len(digest.papers) for digest in digests)
    assert manifest["months"] == sorted({digest.day[:7] for digest in digests}, reverse=True)
    ElementTree.fromstring((dist / "feed.xml").read_text(encoding="utf-8"))
    index = (dist / "index.html").read_text(encoding="utf-8")
    assert f'<time datetime="{digests[0].day}">{digests[0].day}</time>' in index
