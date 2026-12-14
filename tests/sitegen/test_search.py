"""全站检索索引。"""

from zotero_arxiv_daily.sitegen.search import build_search_index
from tests.sitegen.samples import DAY_ONE, DAY_TWO, EMPTY_DAY


def test_search_index_is_sharded_by_month(make_digest):
    digests = [
        make_digest("2026-12-02", DAY_TWO),
        make_digest("2026-12-01", DAY_ONE),
        make_digest("2026-11-30", EMPTY_DAY),
    ]

    manifest, shards = build_search_index(digests)

    assert manifest == {"months": ["2026-12", "2026-11"], "papers": 3}
    assert set(shards) == {"2026-12", "2026-11"}
    assert shards["2026-11"]["papers"] == []
    assert shards["2026-12"]["papers"] == [
        ["2026-12-02", 1, "First <script>alert(1)</script> paper", "Bo Zheng", "Alibaba Group; CASIA", "4.348", 1],
        ["2026-12-02", 2, "Second paper", "Alice, Bob", "", "3.500", 1],
        ["2026-12-01", 1, "Older paper", "Carol", "", "3.100", 0],
    ]


def test_search_index_without_digests():
    manifest, shards = build_search_index([])

    assert manifest == {"months": [], "papers": 0}
    assert shards == {}
