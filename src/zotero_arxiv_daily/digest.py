# -*- coding: utf-8 -*-
"""每日日报 Markdown 格式：渲染、解析与回读。

日报是管线的落盘产物，也是静态站点的唯一数据源，所以格式只在本模块定义一次：
`render_markdown()` 写出，`parse_daily_markdown()` 读回，
`load_daily_papers()` 再把读回的结果还原成 `Paper`（用于同日重建速览）。

模块导入只依赖标准库：静态站点构建只需要日报格式本身，不应为此加载 LLM 相关依赖。
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # 仅供类型标注；运行时在 load_daily_papers 内按需导入
    from .protocol import Paper

# 速览字段名：前三项是论文本身，第四项是相对研究方向的判断，代码线索按需追加
VERDICT_FIELD = "方向关联"
REPRODUCTION_FIELD = "代码复现线索"
OVERVIEW_FIELDS = ("研究问题", "方法", "结果与证据", VERDICT_FIELD)

_BLOCK_RE = re.compile(
    r"(?m)^##\s+(\d+)\.\s+(?P<title>[^\n]+?)\s*\n(?P<body>.*?)(?=^##\s+\d+\.\s+|\Z)",
    re.DOTALL,
)
_HEADING_RE = re.compile(r"(?m)^#\s+(.+)$")
_META_RE = re.compile(r"^\s*`相似度\s+([^`]*)`\s*(?:｜(?P<meta>.*))?$")
_FIELD_RE = re.compile(r"^\*\*([^*]+)\*\*[：:]\s*(.+)$")
_LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
_DETAILS_RE = re.compile(r"<details>\s*<summary>.*?</summary>(.*?)</details>", re.DOTALL)


@dataclass(frozen=True)
class DigestPaper:
    """日报中的一篇论文。"""

    rank: int
    title: str
    score: float | None
    authors: tuple[str, ...]
    affiliations: tuple[str, ...]
    fields: tuple[tuple[str, str], ...]
    abstract: str
    url: str | None
    pdf_url: str | None
    code_url: str | None


@dataclass(frozen=True)
class DailyDigest:
    """单日日报。`day` 取自文件名（YYYY-MM-DD）。"""

    day: str
    heading: str
    note: str
    papers: tuple[DigestPaper, ...]


def _one_line(value: str) -> str:
    """将速览字段压成单行，避免模型换行破坏日报结构。"""
    return " ".join(value.split())


def _escape_markdown(value: str) -> str:
    """转义用户和模型文本中的 Markdown 符号，保持卡片结构稳定。"""
    return re.sub(r"([\\`*_{}\[\]()<>])", r"\\\1", value)


def _unescape_markdown(value: str) -> str:
    """读取本程序写出的 Markdown 时还原标题和元数据文本。"""
    return re.sub(r"\\([\\`*_{}\[\]()<>])", r"\1", value)


def render_markdown(papers) -> str:
    """把排序后的论文渲染成便于初筛的单日 Markdown。"""
    lines = [
        f"# 每日 arXiv 精选 · {datetime.now():%Y-%m-%d}",
        "",
        f"> 共 {len(papers)} 篇，按 Zotero 兴趣画像相似度排序。速览依据论文摘要生成；仅在论文文本明确提供复现细节时显示，代码仓库链接取自论文。",
        "",
    ]
    for i, p in enumerate(papers, 1):
        score = f"{p.score:.3f}" if p.score is not None else "-"
        authors = ", ".join(p.authors[:6]) + (" et al." if len(p.authors) > 6 else "")
        lines.append(f"## {i}. {_escape_markdown(p.title)}")
        lines.append("")
        metadata = _escape_markdown(authors)
        if p.affiliations:
            metadata += f" ｜ {_escape_markdown('; '.join(p.affiliations[:3]))}"
        lines.append(f"`相似度 {score}` ｜ {metadata}")
        lines.append("")
        if p.overview:
            overview_lines = [
                f"**{label}**：{_escape_markdown(_one_line(value))}"
                for label, value in (
                    (OVERVIEW_FIELDS[0], p.overview.research_problem),
                    (OVERVIEW_FIELDS[1], p.overview.method),
                    (OVERVIEW_FIELDS[2], p.overview.evidence),
                    (OVERVIEW_FIELDS[3], p.overview.interest_fit),
                )
            ]
            if p.code_url and p.overview.reproduction_notes:
                overview_lines.append(
                    f"**{REPRODUCTION_FIELD}**：{_escape_markdown(_one_line(p.overview.reproduction_notes))}"
                )
            for line in overview_lines:
                lines.extend([line, ""])
        else:
            lines.extend(["**论文速览**：暂未生成，请参考原始摘要和原文。", ""])
        snippet = (p.abstract or "").strip()
        if snippet:
            lines.extend(["<details>", "<summary>原始摘要</summary>", ""])
            lines.extend(f"> {line}" for line in snippet.splitlines())
            lines.extend(["", "</details>", ""])
        link = f"[原文]({p.url})"
        if p.pdf_url:
            link += f" ｜ [PDF]({p.pdf_url})"
        if p.code_url:
            link += f" ｜ [代码仓库]({p.code_url})"
        lines.append(link)
        lines.append("")
    return "\n".join(lines)


def write_daily_markdown(papers, out_dir: str) -> str:
    """写入 <out_dir>/YYYY-MM-DD.md，返回文件路径。"""
    path = Path(out_dir) / f"{datetime.now():%Y-%m-%d}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_markdown(papers), encoding="utf-8")
    return str(path)


def _split_people(text: str, separator: str) -> list[str]:
    """拆分作者或机构列表，并去掉截断标记 et al.。"""
    names = [_unescape_markdown(name.strip()) for name in text.split(separator)]
    names = [name for name in names if name]
    if names and names[-1].lower() == "et al.":
        names.pop()
    return names


def _extract_abstract(body: str) -> tuple[str, str]:
    """返回（摘要, 去掉折叠块后的正文）。无折叠块时取链接行之前的引用行。"""
    match = _DETAILS_RE.search(body)
    if match:
        source = match.group(1)
        rest = body[: match.start()] + body[match.end() :]
    else:
        rest = body
        source = body.split("[原文]", 1)[0]
    lines = [
        line.lstrip()[1:].lstrip()
        for line in source.splitlines()
        if line.lstrip().startswith(">")
    ]
    return "\n".join(lines).strip(), rest


def _parse_block(rank: int, title: str, body: str) -> DigestPaper:
    abstract, content = _extract_abstract(body)
    lines = [line.strip() for line in content.splitlines()]

    meta_line = next((line for line in lines if _META_RE.match(line)), None)
    score = None
    authors: list[str] = []
    affiliations: list[str] = []
    if meta_line is not None:
        meta_match = _META_RE.match(meta_line)
        try:
            score = float(meta_match.group(1))
        except ValueError:
            score = None
        parts = [part.strip() for part in (meta_match.group("meta") or "").split("｜")]
        if parts and parts[0]:
            authors = _split_people(parts[0], ",")
        for part in parts[1:]:
            affiliations.extend(_split_people(part, ";"))

    fields = []
    for line in lines:
        field_match = _FIELD_RE.match(line)
        if field_match:
            fields.append(
                (field_match.group(1).strip(), _unescape_markdown(field_match.group(2).strip()))
            )

    links = _LINK_RE.findall(content)
    return DigestPaper(
        rank=rank,
        title=_unescape_markdown(title.strip()),
        score=score,
        authors=tuple(authors),
        affiliations=tuple(affiliations),
        fields=tuple(fields),
        abstract=abstract,
        url=next((value for label, value in links if label == "原文"), None),
        pdf_url=next((value for label, value in links if label == "PDF"), None),
        code_url=next((value for label, value in links if "代码" in label), None),
    )


def parse_daily_markdown(path: str | Path) -> DailyDigest:
    """把单日日报读成结构化数据；没有论文块时 papers 为空。"""
    path = Path(path)
    text = path.read_text(encoding="utf-8")
    heading_match = _HEADING_RE.search(text)
    heading = heading_match.group(1).strip() if heading_match else ""

    first_block = _BLOCK_RE.search(text)
    preamble = text[: first_block.start()] if first_block else text
    note = " ".join(
        line.lstrip()[1:].strip()
        for line in preamble.splitlines()
        if line.lstrip().startswith(">")
    ).strip()

    papers = tuple(
        _parse_block(int(rank), title, body)
        for rank, title, body in _BLOCK_RE.findall(text)
    )
    return DailyDigest(day=path.stem, heading=heading, note=note, papers=papers)


def load_daily_papers(markdown_path: str | Path) -> list[Paper]:
    """从既有日报读取论文、摘要和链接，供当天重新生成速览。"""
    from .protocol import Paper  # 延迟导入：只有管线回读时才需要 Paper 及其依赖

    digest = parse_daily_markdown(markdown_path)
    papers = [
        Paper(
            source="arxiv",
            title=paper.title,
            authors=list(paper.authors),
            abstract=paper.abstract,
            url=paper.url,
            pdf_url=paper.pdf_url,
            affiliations=list(paper.affiliations) or None,
            score=paper.score,
            code_url=paper.code_url,
        )
        for paper in digest.papers
        if paper.url
    ]
    if not papers:
        raise ValueError(f"No papers could be read from daily digest: {markdown_path}")
    return papers
