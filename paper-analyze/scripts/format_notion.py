"""Format paper data into Notion-flavored markdown."""

from typing import Dict, List, Optional


def _authors_str(authors) -> str:
    if isinstance(authors, list):
        return ", ".join(
            a if isinstance(a, str) else a.get("name", "Unknown") for a in authors
        )
    return str(authors)


def _arxiv_link(arxiv_id: str) -> str:
    return f"https://arxiv.org/abs/{arxiv_id}"


def _pdf_link(arxiv_id: str) -> str:
    return f"https://arxiv.org/pdf/{arxiv_id}"


def format_digest_page(papers: List[Dict], date: str, total_found: int) -> str:
    """Format the daily digest page content in Notion-flavored markdown."""
    lines = []
    lines.append(f"# {date} Paper Digest")
    lines.append(f"AI Agents & Agent Security | {total_found} papers found")
    lines.append("")

    top_papers = papers[:3]
    if top_papers:
        lines.append("## Top Papers")
        lines.append("")
        for i, p in enumerate(top_papers, 1):
            arxiv_id = p.get("arxiv_id", "unknown")
            score = p.get("scores", {}).get("recommendation", "N/A")
            cats = ", ".join(p.get("categories", [])[:2])
            authors = _authors_str(p.get("authors", []))
            summary = p.get("one_line_summary", "")
            lines.append(f"{i}. **{p['title']}** — {authors}")
            lines.append(
                f"   Score: {score} | {cats} | "
                f"[arXiv]({_arxiv_link(arxiv_id)}) | "
                f"[PDF]({_pdf_link(arxiv_id)})"
            )
            if summary:
                lines.append(f"   > {summary}")
            lines.append("")

    lines.append("## All Papers")
    lines.append("")

    lines.append('<table fit-page-width="true" header-row="true">')
    lines.append("\t<colgroup>")
    for _ in range(5):
        lines.append("\t\t<col>")
    lines.append("\t</colgroup>")
    lines.append("\t<tr>")
    for h in ["#", "Title", "Score", "Category", "Link"]:
        lines.append(f"\t\t<td>{h}</td>")
    lines.append("\t</tr>")

    for i, p in enumerate(papers, 1):
        arxiv_id = p.get("arxiv_id", "unknown")
        score = p.get("scores", {}).get("recommendation", "N/A")
        cats = ", ".join(p.get("categories", [])[:2])
        lines.append("\t<tr>")
        lines.append(f"\t\t<td>{i}</td>")
        lines.append(f"\t\t<td>{p['title']}</td>")
        lines.append(f"\t\t<td>{score}</td>")
        lines.append(f"\t\t<td>{cats}</td>")
        lines.append(f"\t\t<td>[arXiv]({_arxiv_link(arxiv_id)})</td>")
        lines.append("\t</tr>")

    lines.append("</table>")

    return "\n".join(lines)


def format_detailed_page(
    paper: Dict,
    analysis: Dict,
    image_urls: Optional[List[str]] = None,
) -> str:
    """Format a detailed paper analysis page in Notion-flavored markdown."""
    arxiv_id = paper.get("arxiv_id", "unknown")
    authors = _authors_str(paper.get("authors", []))
    cats = ", ".join(paper.get("categories", [])[:3])
    published = paper.get("published", paper.get("publicationDate", ""))
    abstract = paper.get("summary", paper.get("abstract", ""))

    lines = []
    lines.append(f"# {paper['title']}")
    lines.append("")
    lines.append(f"{authors} | {published} | {cats}")
    lines.append(f"[arXiv]({_arxiv_link(arxiv_id)}) | [PDF]({_pdf_link(arxiv_id)})")
    lines.append("")
    lines.append("## Abstract")
    lines.append("")
    lines.append(abstract)
    lines.append("")

    contributions = analysis.get("key_contributions", [])
    if contributions:
        lines.append("## Key Contributions")
        lines.append("")
        for c in contributions:
            lines.append(f"- {c}")
        lines.append("")

    method = analysis.get("method_overview", "")
    if method:
        lines.append("## Method Overview")
        lines.append("")
        lines.append(method)
        lines.append("")

    if image_urls:
        for i, url in enumerate(image_urls[:3]):
            lines.append(f"![Figure {i + 1}]({url})")
            lines.append("")

    results = analysis.get("results_impact", "")
    if results:
        lines.append("## Results & Impact")
        lines.append("")
        lines.append(results)
        lines.append("")

    relevance = analysis.get("relevance", "")
    if relevance:
        lines.append("## Relevance to AI Agents/Security")
        lines.append("")
        lines.append(relevance)
        lines.append("")

    return "\n".join(lines)
