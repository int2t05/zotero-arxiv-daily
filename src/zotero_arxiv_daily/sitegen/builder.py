# -*- coding: utf-8 -*-
"""构建编排与命令行入口：扫描 site/daily/*.md，生成可发布到 GitHub Pages 的静态站。"""
from __future__ import annotations

import argparse
import json
import os
import shutil
from datetime import date
from pathlib import Path

from ..digest import DailyDigest, parse_daily_markdown
from .common import DEFAULT_SITE_URL, normalize_site_url
from .feed import render_atom_feed
from .render import render_digest_page, render_home_without_digests, render_search_page
from .search import build_search_index

ASSETS_DIR = Path(__file__).resolve().parent / "assets"
ASSET_FILES = ("tokens.css", "site.css", "app.js", "search.js")


def _is_date(name: str) -> bool:
    try:
        date.fromisoformat(name)
    except ValueError:
        return False
    return True


def _guard_output(dist_path: Path, sources: list[Path]) -> None:
    """构建会先清空输出目录；拒绝任何会连带删掉站点源目录的输出位置。"""
    dist = dist_path.resolve()
    for source in sources:
        resolved = source.resolve()
        if dist == resolved or dist in resolved.parents:
            raise ValueError(f"Refusing to build into {dist_path}: it would remove {source}")


def load_digests(daily_dir: Path) -> list[DailyDigest]:
    """读取全部日报，按日期从新到旧排序；非日期文件名直接忽略。"""
    if not daily_dir.is_dir():
        return []
    paths = [path for path in daily_dir.glob("*.md") if _is_date(path.stem)]
    return [parse_daily_markdown(path) for path in sorted(paths, key=lambda path: path.stem, reverse=True)]


def build_site(
    site_dir: Path | str = "site",
    out_dir: Path | str | None = None,
    site_url: str = DEFAULT_SITE_URL,
) -> Path:
    """生成完整静态站点，返回输出目录。"""
    site_path = Path(site_dir)
    dist_path = Path(out_dir) if out_dir else site_path / "dist"
    daily_src = site_path / "daily"
    public_src = site_path / "public"
    _guard_output(dist_path, [site_path, daily_src, public_src])
    site_url = normalize_site_url(site_url)

    digests = load_digests(daily_src)

    if dist_path.exists():
        shutil.rmtree(dist_path)
    (dist_path / "assets" / "search").mkdir(parents=True)
    (dist_path / "daily").mkdir(parents=True)

    for name in ASSET_FILES:
        shutil.copy2(ASSETS_DIR / name, dist_path / "assets" / name)
    favicon = public_src / "favicon.svg"
    if favicon.is_file():
        shutil.copy2(favicon, dist_path / "favicon.svg")
    (dist_path / ".nojekyll").write_text("", encoding="utf-8")

    def write(relative: str, text: str) -> None:
        (dist_path / relative).write_text(text, encoding="utf-8", newline="\n")

    for digest in digests:
        write(
            f"daily/{digest.day}.html",
            render_digest_page(digest, digests, prefix="../", site_url=site_url, is_home=False),
        )
    if digests:
        home = render_digest_page(digests[0], digests, prefix="./", site_url=site_url, is_home=True)
    else:
        home = render_home_without_digests(prefix="./", site_url=site_url)
    write("index.html", home)

    manifest, shards = build_search_index(digests)
    write("search.html", render_search_page(digests, prefix="./", site_url=site_url, manifest=manifest))
    for month, shard in shards.items():
        write(
            f"assets/search/{month}.json",
            json.dumps(shard, ensure_ascii=False, separators=(",", ":")),
        )

    write("feed.xml", render_atom_feed(digests, site_url))
    return dist_path


def main() -> None:
    parser = argparse.ArgumentParser(description="构建 zotero-arxiv-daily 纯静态站点")
    parser.add_argument("--site-dir", default="site", help="站点源目录（含 daily/ 与 public/）")
    parser.add_argument("--out-dir", default=None, help="静态输出目录（默认 site/dist）")
    parser.add_argument(
        "--site-url",
        default=os.environ.get("SITE_URL") or DEFAULT_SITE_URL,
        help="站点根地址，用于绝对链接、订阅源与检索索引（也可用环境变量 SITE_URL）",
    )
    args = parser.parse_args()
    out = build_site(args.site_dir, args.out_dir, args.site_url)
    print(f"Static site built: {out}")


if __name__ == "__main__":
    main()
