"""HTML 渲染：归档、节奏、论文卡片、统计曲线与空期页面。"""

from zotero_arxiv_daily.sitegen.render import render_digest_page
from tests.sitegen.samples import (
    DAY_ONE,
    DAY_TWO,
    DOI_DAY,
    EMPTY_DAY,
    EXPLAINED_EMPTY_DAY,
    UNSAFE_LINK_DAY,
)

SITE_URL = "https://example.com/zad/"


def render(make_digest, day, text, digests=None, is_home=False):
    digest = make_digest(day, text)
    return render_digest_page(
        digest,
        digests or [digest],
        prefix="./",
        site_url=SITE_URL,
        is_home=is_home,
    )


def test_archive_groups_by_month_and_marks_the_active_day(make_digest):
    newest = make_digest("2026-12-02", DAY_TWO)
    older = make_digest("2026-12-01", DAY_ONE)
    november = make_digest("2026-11-30", EMPTY_DAY)

    html = render_digest_page(
        newest, [newest, older, november], prefix="./", site_url=SITE_URL, is_home=False
    )

    assert html.count('<h2 class="archive-month">') == 2
    assert '<h2 class="archive-month">2026 年 12 月</h2>' in html
    assert '<h2 class="archive-month">2026 年 11 月</h2>' in html
    assert (
        '<a class="archive-link is-active" aria-current="page" href="./daily/2026-12-02.html">'
        '<time datetime="2026-12-02">12-02</time>'
        '<span class="archive-weekday">周三</span>'
        '<span class="archive-count">2</span></a>'
    ) in html
    assert '<span class="archive-weekday">周一</span>' in html
    assert '<span class="archive-count">0</span>' in html


def test_rhythm_grid_covers_eight_weeks(make_digest):
    newest = make_digest("2026-12-02", DAY_TWO)

    html = render_digest_page(
        newest, [newest], prefix="./", site_url=SITE_URL, is_home=False
    )

    assert html.count('class="rhythm-cell') == 56
    assert html.count('class="rhythm-cell lvl-2 is-active"') == 1
    assert 'title="2026-12-02 · 2 篇"' in html


def test_paper_card_highlights_verdict_and_reproduction_rows(make_digest):
    html = render(make_digest, "2026-12-02", DAY_TWO)

    assert '<div class="overview-row"><dt>研究问题</dt><dd>问题一。</dd></div>' in html
    assert (
        '<div class="overview-row overview-row--verdict"><dt>方向关联</dt><dd>关联一。</dd></div>'
        in html
    )
    assert (
        '<div class="overview-row overview-row--repro"><dt>代码复现线索</dt><dd>线索二。</dd></div>'
        in html
    )
    assert '<span class="paper-id">arXiv:2612.10949</span>' in html
    assert 'title="example/repo"' in html
    assert '<div class="abstract-text" lang="en">Abstract one.</div>' in html
    assert '&lt;script&gt;alert(1)&lt;/script&gt;' in html
    assert '<script>alert(1)</script>' not in html


def test_paper_card_drops_unsafe_links(make_digest):
    html = render(make_digest, "2026-11-28", UNSAFE_LINK_DAY)

    assert "javascript:" not in html
    assert "data:text/html" not in html
    assert '<h2 class="paper-title" lang="en">Paper with an unsafe link</h2>' in html
    assert 'class="action-link' not in html


def test_paper_card_shows_doi_for_non_arxiv_sources(make_digest):
    html = render(make_digest, "2026-11-27", DOI_DAY)

    assert '<span class="paper-id">DOI:10.1101/2026.11.04.123456</span>' in html


def test_score_curve_maps_scores_to_the_plot(make_digest):
    html = render(make_digest, "2026-12-02", DAY_TWO)

    assert 'data-score-curve data-points="5.0,6.0 195.0,42.0"' in html
    assert 'data-scores="4.348,3.500"' in html
    assert '<span>第 1 篇<b>4.348</b></span><span>第 2 篇<b>3.500</b></span>' in html


def test_score_curve_is_skipped_without_enough_scores(make_digest):
    html = render(make_digest, "2026-12-01", DAY_ONE)

    assert "data-score-curve" not in html
    assert '<div class="rail-stat-val">1</div>' in html


def test_pagers_link_to_adjacent_days(make_digest):
    newest = make_digest("2026-12-02", DAY_TWO)
    older = make_digest("2026-12-01", DAY_ONE)

    newest_html = render_digest_page(
        newest, [newest, older], prefix="./", site_url=SITE_URL, is_home=True
    )
    older_html = render_digest_page(
        older, [newest, older], prefix="./", site_url=SITE_URL, is_home=False
    )

    assert '<a class="pager-chip" href="./daily/2026-12-01.html" rel="prev"' in newest_html
    assert 'href="./daily/2026-12-02.html" rel="next"' not in newest_html
    assert '<span class="pager-dir">上一期</span><span class="pager-date">2026-12-01</span>' in newest_html
    assert '<span class="pager-dir">下一期</span><span class="pager-date">2026-12-02</span>' in older_html
    assert "最新推送" in newest_html
    assert "每日精选" in older_html


def test_empty_day_shows_note_and_rhythm_hint(make_digest):
    default_html = render(make_digest, "2026-11-30", EMPTY_DAY)
    explained_html = render(make_digest, "2026-11-29", EXPLAINED_EMPTY_DAY)

    assert "本期无新增匹配论文" in default_html
    assert "今日无匹配的新论文（或数据源暂不可用）。" in default_html
    assert "空期属于正常节奏" in default_html
    assert "data-paper-search" not in default_html
    assert "right-rail" not in default_html

    assert "当日因仓库迁移未执行采集。" in explained_html
    assert "空期属于正常节奏" not in explained_html
