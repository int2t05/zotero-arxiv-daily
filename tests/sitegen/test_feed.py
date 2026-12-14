"""Atom 订阅源。"""

from xml.etree import ElementTree

from zotero_arxiv_daily.sitegen.feed import FEED_DAYS, render_atom_feed
from tests.sitegen.samples import DAY_ONE, DAY_TWO, EMPTY_DAY

ATOM = "{http://www.w3.org/2005/Atom}"
SITE_URL = "https://example.com/zad/"


def test_feed_is_well_formed_and_lists_days_newest_first(make_digest):
    digests = [
        make_digest("2026-12-02", DAY_TWO),
        make_digest("2026-12-01", DAY_ONE),
        make_digest("2026-11-30", EMPTY_DAY),
    ]

    raw = render_atom_feed(digests, SITE_URL)
    feed = ElementTree.fromstring(raw)

    assert feed.tag == f"{ATOM}feed"
    assert feed.findtext(f"{ATOM}title") == "每日 arXiv 精选"
    assert feed.findtext(f"{ATOM}updated") == "2026-12-02T00:00:00Z"
    entries = feed.findall(f"{ATOM}entry")
    assert [entry.findtext(f"{ATOM}title") for entry in entries] == [
        "2026-12-02 · 2 篇",
        "2026-12-01 · 1 篇",
        "2026-11-30 · 0 篇",
    ]
    first = entries[0]
    assert first.findtext(f"{ATOM}id") == f"{SITE_URL}daily/2026-12-02.html"
    assert first.find(f"{ATOM}link").get("href") == f"{SITE_URL}daily/2026-12-02.html"
    assert first.findtext(f"{ATOM}updated") == "2026-12-02T00:00:00Z"
    content = first.find(f"{ATOM}content")
    assert content.get("type") == "html"
    # 原始 XML 里正文是转义过的 HTML；解析后得到的就是这段 HTML 本身
    assert "&lt;ol&gt;" in raw
    assert "&amp;lt;script&amp;gt;alert(1)&amp;lt;/script&amp;gt;" in raw
    assert "<script>alert(1)</script>" not in raw
    assert content.text.startswith("<ol>")
    # 标题在正文 HTML 里再转义一次，阅读器渲染时只会显示字面文本
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in content.text
    assert "<script>" not in content.text
    assert "https://arxiv.org/abs/2612.10949v1" in content.text
    assert "今日无匹配的新论文" in entries[2].findtext(f"{ATOM}content")


def test_feed_keeps_only_the_latest_days(make_digest):
    digests = [
        make_digest(f"2026-12-{day:02d}", DAY_ONE)
        for day in range(FEED_DAYS + 3, 0, -1)
    ]

    feed = ElementTree.fromstring(render_atom_feed(digests, SITE_URL))

    entries = feed.findall(f"{ATOM}entry")
    assert len(entries) == FEED_DAYS
    assert entries[0].findtext(f"{ATOM}title") == f"2026-12-{FEED_DAYS + 3:02d} · 1 篇"


def test_feed_without_digests_is_valid(make_digest):
    feed = ElementTree.fromstring(render_atom_feed([], SITE_URL))

    assert feed.findall(f"{ATOM}entry") == []
    assert feed.findtext(f"{ATOM}updated").endswith("Z")
