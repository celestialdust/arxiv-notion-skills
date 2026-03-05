# Arxiv-to-Notion Daily Paper Pipeline — Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a Claude Code skill that fetches, scores, and summarizes daily arXiv papers on AI Agents & Agent Security, then pushes them to Notion via MCP.

**Architecture:** Python scripts handle arXiv/Semantic Scholar search and scoring. Claude Code skill orchestrates the pipeline: run search → LLM summarization → Notion MCP writes. Output goes to a "Daily Papers" page under AI Agents in Notion.

**Tech Stack:** Python 3.8+ (uv), PyYAML, requests, Claude Code skills, Notion MCP

**Design Doc:** `docs/plans/2026-03-04-arxiv-notion-pipeline-design.md`

---

## Task 1: Project Setup

**Files:**
- Create: `pyproject.toml`
- Create: `config.yaml`
- Create: `.python-version`

**Step 1: Initialize project with uv**

```bash
cd "/Users/xuejoey/Documents/github/Arxiv-Notion skills"
uv init --no-readme
```

**Step 2: Add dependencies**

```bash
uv add pyyaml requests
```

**Step 3: Create config.yaml**

```yaml
research_domains:
  "AI Agents":
    keywords:
      - "AI agent"
      - "LLM agent"
      - "multi-agent"
      - "autonomous agent"
      - "tool use"
      - "function calling"
      - "agentic"
      - "MCP"
      - "model context protocol"
      - "agent framework"
      - "agent orchestration"
      - "ReAct"
      - "chain-of-thought"
      - "planning"
      - "code agent"
      - "coding agent"
      - "computer use"
      - "web agent"
      - "browser agent"
    arxiv_categories:
      - "cs.AI"
      - "cs.MA"
    priority: 5
  "Agent Security":
    keywords:
      - "agent security"
      - "agent safety"
      - "adversarial agent"
      - "jailbreak"
      - "prompt injection"
      - "red teaming"
      - "guardrails"
      - "alignment"
      - "sandboxing"
      - "tool poisoning"
      - "indirect prompt injection"
    arxiv_categories:
      - "cs.AI"
      - "cs.CR"
    priority: 5

excluded_keywords:
  - "survey"
  - "review"
  - "3D"
  - "robotics"
```

**Step 4: Commit**

```bash
git init
git add pyproject.toml config.yaml .python-version uv.lock
git commit -m "feat: initialize project with uv and config"
```

---

## Task 2: Port search_arxiv.py

**Files:**
- Create: `scripts/search_arxiv.py`
- Source: `/tmp/evil-read-arxiv/start-my-day/scripts/search_arxiv.py`

**Step 1: Write test for search_arxiv core functions**

```python
# tests/test_search_arxiv.py
import json
from unittest.mock import patch, MagicMock
from scripts.search_arxiv import (
    load_research_config,
    calculate_date_windows,
    parse_arxiv_xml,
    calculate_relevance_score,
    calculate_recency_score,
    calculate_quality_score,
    calculate_recommendation_score,
    filter_and_score_papers,
)
from datetime import datetime


def test_calculate_date_windows():
    target = datetime(2026, 3, 4)
    w30_start, w30_end, w1y_start, w1y_end = calculate_date_windows(target)
    assert w30_end == target
    assert (w30_end - w30_start).days == 30
    assert (target - w1y_start).days == 365


def test_calculate_relevance_score_matches_keywords():
    paper = {
        "title": "Multi-Agent LLM Framework for Tool Use",
        "summary": "We propose an AI agent system.",
        "categories": ["cs.AI"],
    }
    domains = {
        "AI Agents": {
            "keywords": ["AI agent", "multi-agent", "tool use"],
            "arxiv_categories": ["cs.AI", "cs.MA"],
        }
    }
    score, domain, keywords = calculate_relevance_score(paper, domains, [])
    assert score > 0
    assert domain == "AI Agents"
    assert len(keywords) > 0


def test_calculate_relevance_score_excluded():
    paper = {
        "title": "A Survey of AI Agents",
        "summary": "This survey covers...",
        "categories": ["cs.AI"],
    }
    domains = {
        "AI Agents": {
            "keywords": ["AI agent"],
            "arxiv_categories": ["cs.AI"],
        }
    }
    score, domain, keywords = calculate_relevance_score(paper, domains, ["survey"])
    assert score == 0


def test_calculate_recency_score():
    recent = datetime.now()
    assert calculate_recency_score(recent) == 3.0
    assert calculate_recency_score(None) == 0


def test_calculate_quality_score():
    high_quality = "We propose a novel framework that outperforms state-of-the-art methods."
    low_quality = "We discuss some observations."
    assert calculate_quality_score(high_quality) > calculate_quality_score(low_quality)


def test_filter_and_score_papers():
    papers = [
        {
            "title": "AI Agent Framework",
            "summary": "A novel AI agent system with tool use capabilities.",
            "categories": ["cs.AI"],
            "published_date": datetime.now(),
            "source": "arxiv",
        },
        {
            "title": "3D Rendering Methods",
            "summary": "A method for 3D rendering.",
            "categories": ["cs.CV"],
            "published_date": datetime.now(),
            "source": "arxiv",
        },
    ]
    config = {
        "research_domains": {
            "AI Agents": {
                "keywords": ["AI agent", "tool use"],
                "arxiv_categories": ["cs.AI"],
            }
        },
        "excluded_keywords": ["3D"],
    }
    scored = filter_and_score_papers(papers, config)
    assert len(scored) == 1
    assert scored[0]["title"] == "AI Agent Framework"
    assert "scores" in scored[0]
```

**Step 2: Run test to verify it fails**

```bash
uv run pytest tests/test_search_arxiv.py -v
```

Expected: FAIL (module not found)

**Step 3: Copy and adapt search_arxiv.py**

Copy from `/tmp/evil-read-arxiv/start-my-day/scripts/search_arxiv.py` with these changes:
- Remove `OBSIDIAN_VAULT_PATH` references from `main()`
- Update default categories to `cs.AI,cs.MA,cs.CR`
- Update `ARXIV_CATEGORY_KEYWORDS` to include agent-specific terms:
  ```python
  ARXIV_CATEGORY_KEYWORDS = {
      "cs.AI": "artificial intelligence AI agent",
      "cs.MA": "multi-agent systems autonomous agents",
      "cs.CR": "security adversarial jailbreak prompt injection",
  }
  ```
- Change `main()` config default to look for `config.yaml` in project root
- Keep all scoring logic unchanged — it works well as-is

**Step 4: Run test to verify it passes**

```bash
uv run pytest tests/test_search_arxiv.py -v
```

Expected: PASS

**Step 5: Commit**

```bash
git add scripts/search_arxiv.py tests/test_search_arxiv.py
git commit -m "feat: port search_arxiv.py with AI agent/security focus"
```

---

## Task 3: Build ar5iv Image URL Extractor

**Files:**
- Create: `scripts/fetch_paper_images.py`
- Create: `tests/test_fetch_paper_images.py`

**Step 1: Write test**

```python
# tests/test_fetch_paper_images.py
from scripts.fetch_paper_images import extract_ar5iv_image_urls, build_ar5iv_url


def test_build_ar5iv_url():
    assert build_ar5iv_url("2403.12345") == "https://ar5iv.labs.arxiv.org/html/2403.12345"


def test_extract_ar5iv_image_urls_returns_list():
    # With a mock HTML containing img tags
    html = '''
    <html><body>
    <figure>
        <img src="/html/2403.12345/extracted/img1.png" alt="Figure 1">
    </figure>
    <figure>
        <img src="/html/2403.12345/extracted/img2.png" alt="Figure 2">
    </figure>
    </body></html>
    '''
    urls = extract_ar5iv_image_urls(html, "2403.12345")
    assert len(urls) >= 2
    assert all(url.startswith("https://") for url in urls)
```

**Step 2: Run test — should FAIL**

```bash
uv run pytest tests/test_fetch_paper_images.py -v
```

**Step 3: Implement**

```python
# scripts/fetch_paper_images.py
"""Extract figure image URLs from ar5iv HTML versions of arXiv papers."""

import re
import logging
from typing import List, Optional
import urllib.request

logger = logging.getLogger(__name__)

AR5IV_BASE = "https://ar5iv.labs.arxiv.org"


def build_ar5iv_url(arxiv_id: str) -> str:
    return f"{AR5IV_BASE}/html/{arxiv_id}"


def extract_ar5iv_image_urls(html: str, arxiv_id: str) -> List[str]:
    """Extract figure image URLs from ar5iv HTML content."""
    img_pattern = re.compile(r'<img[^>]+src="([^"]+)"[^>]*>', re.IGNORECASE)
    matches = img_pattern.findall(html)

    figure_urls = []
    for src in matches:
        # Skip tiny icons, logos, mathjax images
        if any(skip in src.lower() for skip in ["icon", "logo", "mathjax", "badge", "avatar"]):
            continue
        # Only keep images from the paper's extracted directory
        if f"/html/{arxiv_id}" in src or src.startswith("extracted/"):
            if src.startswith("/"):
                full_url = f"{AR5IV_BASE}{src}"
            elif src.startswith("http"):
                full_url = src
            else:
                full_url = f"{AR5IV_BASE}/html/{arxiv_id}/{src}"
            figure_urls.append(full_url)

    return figure_urls


def fetch_paper_images(arxiv_id: str, max_images: int = 5) -> List[str]:
    """Fetch image URLs for a paper from ar5iv. Returns empty list on failure."""
    url = build_ar5iv_url(arxiv_id)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "ArxivNotionBot/1.0"})
        with urllib.request.urlopen(req, timeout=30) as response:
            html = response.read().decode("utf-8", errors="replace")
        urls = extract_ar5iv_image_urls(html, arxiv_id)
        return urls[:max_images]
    except Exception as e:
        logger.warning("Failed to fetch ar5iv images for %s: %s", arxiv_id, e)
        return []
```

**Step 4: Run test — should PASS**

```bash
uv run pytest tests/test_fetch_paper_images.py -v
```

**Step 5: Commit**

```bash
git add scripts/fetch_paper_images.py tests/test_fetch_paper_images.py
git commit -m "feat: add ar5iv image URL extractor"
```

---

## Task 4: Create Notion Page Formatter

**Files:**
- Create: `scripts/format_notion.py`
- Create: `tests/test_format_notion.py`

This module formats paper data into Notion-flavored markdown strings. It does NOT call the Notion API — the Claude Code skill handles that via MCP.

**Step 1: Write test**

```python
# tests/test_format_notion.py
from scripts.format_notion import format_digest_page, format_detailed_page
from datetime import datetime


def test_format_digest_page():
    papers = [
        {
            "title": "Multi-Agent LLM Framework",
            "authors": ["Alice", "Bob"],
            "arxiv_id": "2403.12345",
            "url": "https://arxiv.org/abs/2403.12345",
            "pdf_url": "https://arxiv.org/pdf/2403.12345",
            "categories": ["cs.AI"],
            "scores": {"recommendation": 8.5},
            "matched_domain": "AI Agents",
            "one_line_summary": "A novel multi-agent framework.",
        },
    ]
    content = format_digest_page(
        papers=papers,
        date="2026-03-04",
        total_found=1,
    )
    assert "2026-03-04 Paper Digest" in content
    assert "Multi-Agent LLM Framework" in content
    assert "8.5" in content
    assert "arxiv.org" in content


def test_format_detailed_page():
    paper = {
        "title": "Multi-Agent LLM Framework",
        "authors": ["Alice", "Bob"],
        "arxiv_id": "2403.12345",
        "url": "https://arxiv.org/abs/2403.12345",
        "pdf_url": "https://arxiv.org/pdf/2403.12345",
        "categories": ["cs.AI"],
        "summary": "We propose a framework...",
        "scores": {"recommendation": 8.5},
    }
    analysis = {
        "key_contributions": ["Contribution 1", "Contribution 2"],
        "method_overview": "The method works by...",
        "results_impact": "Achieves SOTA on...",
        "relevance": "This is relevant because...",
    }
    image_urls = ["https://ar5iv.labs.arxiv.org/html/2403.12345/img1.png"]
    content = format_detailed_page(paper, analysis, image_urls)
    assert "Multi-Agent LLM Framework" in content
    assert "Contribution 1" in content
    assert "img1.png" in content
```

**Step 2: Run test — should FAIL**

```bash
uv run pytest tests/test_format_notion.py -v
```

**Step 3: Implement**

```python
# scripts/format_notion.py
"""Format paper data into Notion-flavored markdown."""

from typing import Dict, List, Optional


def _authors_str(authors) -> str:
    if isinstance(authors, list):
        return ", ".join(a if isinstance(a, str) else a.get("name", "Unknown") for a in authors)
    return str(authors)


def _arxiv_link(arxiv_id: str) -> str:
    return f"https://arxiv.org/abs/{arxiv_id}"


def _pdf_link(arxiv_id: str) -> str:
    return f"https://arxiv.org/pdf/{arxiv_id}"


def format_digest_page(papers: List[Dict], date: str, total_found: int) -> str:
    """Format the daily digest page content in Notion-flavored markdown."""
    lines = []
    lines.append(f"AI Agents & Agent Security | {total_found} papers found")
    lines.append("")

    # Top Papers section (first 3)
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
            lines.append(f"   Score: {score} | {cats} | [arXiv]({_arxiv_link(arxiv_id)}) | [PDF]({_pdf_link(arxiv_id)})")
            if summary:
                lines.append(f"   > {summary}")
            lines.append("")

    # All Papers table
    lines.append("## All Papers")
    lines.append("")

    # Use Notion table format
    lines.append('<table fit-page-width="true" header-row="true">')
    lines.append("\t<colgroup>")
    lines.append('\t\t<col>')
    lines.append('\t\t<col>')
    lines.append('\t\t<col>')
    lines.append('\t\t<col>')
    lines.append('\t\t<col>')
    lines.append("\t</colgroup>")
    lines.append("\t<tr>")
    lines.append("\t\t<td>#</td>")
    lines.append("\t\t<td>Title</td>")
    lines.append("\t\t<td>Score</td>")
    lines.append("\t\t<td>Category</td>")
    lines.append("\t\t<td>Link</td>")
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
        lines.append(f'\t\t<td>[arXiv]({_arxiv_link(arxiv_id)})</td>')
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
    lines.append(f"{authors} | {published} | {cats}")
    lines.append(f"[arXiv]({_arxiv_link(arxiv_id)}) | [PDF]({_pdf_link(arxiv_id)})")
    lines.append("")
    lines.append("## Abstract")
    lines.append("")
    lines.append(abstract)
    lines.append("")

    # Key Contributions
    contributions = analysis.get("key_contributions", [])
    if contributions:
        lines.append("## Key Contributions")
        lines.append("")
        for c in contributions:
            lines.append(f"- {c}")
        lines.append("")

    # Method Overview
    method = analysis.get("method_overview", "")
    if method:
        lines.append("## Method Overview")
        lines.append("")
        lines.append(method)
        lines.append("")

    # Insert images
    if image_urls:
        for i, url in enumerate(image_urls[:3]):
            lines.append(f"![Figure {i+1}]({url})")
            lines.append("")

    # Results & Impact
    results = analysis.get("results_impact", "")
    if results:
        lines.append("## Results & Impact")
        lines.append("")
        lines.append(results)
        lines.append("")

    # Relevance
    relevance = analysis.get("relevance", "")
    if relevance:
        lines.append("## Relevance to AI Agents/Security")
        lines.append("")
        lines.append(relevance)
        lines.append("")

    return "\n".join(lines)
```

**Step 4: Run test — should PASS**

```bash
uv run pytest tests/test_format_notion.py -v
```

**Step 5: Commit**

```bash
git add scripts/format_notion.py tests/test_format_notion.py
git commit -m "feat: add Notion page formatter for digest and detailed pages"
```

---

## Task 5: Create the Claude Code Skill — `start-my-day`

**Files:**
- Create: `start-my-day/skill.md`

This is the skill definition that Claude Code reads when the user types "start my day". It orchestrates the entire pipeline.

**Step 1: Write the skill**

```markdown
---
name: start-my-day
description: Fetch, score, and summarize daily arXiv papers on AI Agents & Agent Security, then push to Notion
---

# Daily Paper Pipeline for Notion

## Goal
Search arXiv and Semantic Scholar for papers on AI Agents and Agent Security, score them, generate LLM-powered summaries, and push everything to Notion.

## Prerequisites
- Notion MCP connected (for writing pages)
- Python dependencies installed: `cd "$SKILL_DIR/.." && uv sync`

## Workflow

### Step 1: Determine target date

- No argument: use today's date (YYYY-MM-DD)
- With argument: use provided date (e.g., `start my day 2026-03-01`)

### Step 2: Search and score papers

Run the search script:

```bash
cd "$SKILL_DIR/.."
uv run python scripts/search_arxiv.py \
  --config config.yaml \
  --output /tmp/arxiv_results.json \
  --max-results 200 \
  --top-n 10 \
  --categories "cs.AI,cs.MA,cs.CR" \
  --target-date "{TARGET_DATE}"
```

Read the results from `/tmp/arxiv_results.json`.

### Step 3: Generate LLM summaries

For **all papers** in the results:
- Generate a one-line summary from the abstract
- Store as `one_line_summary` on each paper object

For the **top 3 papers** (highest recommendation score):
- Generate detailed analysis with these sections:
  - `key_contributions`: 3-5 bullet points
  - `method_overview`: 2-3 paragraph summary of the approach
  - `results_impact`: key findings and their significance
  - `relevance`: why this matters for AI Agents/Security research

### Step 4: Fetch images for top 3 papers

For each of the top 3 papers, fetch figure URLs from ar5iv:

```bash
cd "$SKILL_DIR/.."
uv run python -c "
from scripts.fetch_paper_images import fetch_paper_images
import json
urls = fetch_paper_images('{ARXIV_ID}', max_images=3)
print(json.dumps(urls))
"
```

If ar5iv is unavailable, skip images — just link to the PDF.

### Step 5: Create Notion pages

**Important Notion IDs:**
- "AI Agents" page: `17563468-b73b-80b2-8901-fdf200d04d84`
- "Daily Papers" page: created on first run, cached for subsequent runs

**5a: Ensure "Daily Papers" container page exists**

Use Notion MCP `search` to find "Daily Papers" under AI Agents.
If not found, create it:
- Parent: AI Agents page (`17563468-b73b-80b2-8901-fdf200d04d84`)
- Title: "Daily Papers"

**5b: Check for duplicate digest**

Use Notion MCP `search` for "{TARGET_DATE} Paper Digest".
If found, skip creating the digest (or update it).

**5c: Create daily digest page**

Use `scripts/format_notion.py` to generate the content:

```bash
cd "$SKILL_DIR/.."
uv run python -c "
from scripts.format_notion import format_digest_page
import json

with open('/tmp/arxiv_results.json') as f:
    data = json.load(f)

papers = data['top_papers']
# Add one_line_summary to each paper (already generated in Step 3)

content = format_digest_page(
    papers=papers,
    date='{TARGET_DATE}',
    total_found=data['total_unique'],
)
print(content)
"
```

Then use Notion MCP `create-pages` tool:
- Parent: "Daily Papers" page
- Title: "{TARGET_DATE} Paper Digest"
- Content: the formatted digest content

**5d: Create detailed paper pages (top 3)**

For each of the top 3 papers, use `scripts/format_notion.py`:

```bash
cd "$SKILL_DIR/.."
uv run python -c "
from scripts.format_notion import format_detailed_page
import json
# paper, analysis, and image_urls are provided
content = format_detailed_page(paper, analysis, image_urls)
print(content)
"
```

Then use Notion MCP `create-pages` tool:
- Parent: "Daily Papers" page
- Title: paper title
- Content: the formatted detailed content

### Step 6: Present summary to user

After all pages are created, show a summary:

```
## Paper Digest for {TARGET_DATE}

Created {N} pages in Notion > AI > AI Agents > Daily Papers:
- [{TARGET_DATE} Paper Digest](notion_url)
- [Top Paper 1 Title](notion_url)
- [Top Paper 2 Title](notion_url)
- [Top Paper 3 Title](notion_url)

### Top 3 Papers:
1. **Paper Title** (Score: X.X) — one-line summary
2. **Paper Title** (Score: X.X) — one-line summary
3. **Paper Title** (Score: X.X) — one-line summary
```

## Error Handling

- **arXiv API down**: Script retries 3x with backoff. If all fail, report to user.
- **No papers found**: Create digest with "No relevant papers found today."
- **ar5iv unavailable**: Skip images, link to PDF instead.
- **Notion MCP error**: Report the specific error to the user. Do not silently fail.
- **Duplicate digest**: Skip creation, inform user the digest already exists.

## Notes

- The script searches last 30 days (arXiv) + last year hot papers (Semantic Scholar)
- Scoring: relevance 40%, recency 20%, popularity 30%, quality 10%
- All content is in English
- Images come from ar5iv.labs.arxiv.org HTML renders
```

**Step 2: Commit**

```bash
git add start-my-day/skill.md
git commit -m "feat: add start-my-day Claude Code skill for Notion"
```

---

## Task 6: Create the `paper-analyze` Skill

**Files:**
- Create: `paper-analyze/skill.md`

**Step 1: Write the skill**

```markdown
---
name: paper-analyze
description: Deep analysis of a single arXiv paper, pushed to Notion
---

# Paper Analyzer for Notion

## Goal
Perform deep analysis of a specific arXiv paper, generate a comprehensive note, and push to Notion under Daily Papers.

## Input
Accept: arXiv ID (e.g., "2403.12345") or paper title.

## Workflow

### Step 1: Fetch paper metadata

```bash
cd "$SKILL_DIR/.."
uv run python -c "
import urllib.request, json, xml.etree.ElementTree as ET
url = 'https://export.arxiv.org/api/query?id_list={ARXIV_ID}'
with urllib.request.urlopen(url, timeout=30) as r:
    print(r.read().decode('utf-8'))
"
```

Parse the XML to extract: title, authors, abstract, categories, published date.

### Step 2: Fetch paper content

Use WebFetch to read the ar5iv HTML version for full text:
`https://ar5iv.labs.arxiv.org/html/{ARXIV_ID}`

### Step 3: Fetch images

```bash
cd "$SKILL_DIR/.."
uv run python -c "
from scripts.fetch_paper_images import fetch_paper_images
import json
urls = fetch_paper_images('{ARXIV_ID}', max_images=5)
print(json.dumps(urls))
"
```

### Step 4: Generate detailed analysis

Using Claude LLM, analyze the paper and produce:
- Abstract (original)
- Key Contributions (3-5 bullets)
- Method Overview (with architecture description, reference figures)
- Results & Impact (key findings, comparisons with baselines)
- Relevance to AI Agents/Security
- Deep Analysis: strengths, limitations, applicable scenarios
- Related Work: 2-3 related papers for context
- Personal Assessment: quality score, recommendation

### Step 5: Create Notion page

Use `scripts/format_notion.py` `format_detailed_page()` for the content.

Use Notion MCP `create-pages`:
- Parent: "Daily Papers" page under AI Agents
- Title: paper title
- Content: detailed analysis

### Step 6: Report to user

Show the analysis summary and link to the created Notion page.
```

**Step 2: Commit**

```bash
git add paper-analyze/skill.md
git commit -m "feat: add paper-analyze Claude Code skill for Notion"
```

---

## Task 7: Integration Test — End-to-End Dry Run

**Files:**
- Create: `tests/test_integration.py`

**Step 1: Write integration test**

```python
# tests/test_integration.py
"""Integration test: search papers, format output, verify Notion-ready content."""
import json
import os
from datetime import datetime
from scripts.search_arxiv import (
    load_research_config,
    calculate_date_windows,
    filter_and_score_papers,
)
from scripts.format_notion import format_digest_page, format_detailed_page
from scripts.fetch_paper_images import build_ar5iv_url


def test_full_pipeline_with_mock_papers():
    """Test the full pipeline with synthetic paper data."""
    config = load_research_config("config.yaml")
    assert "research_domains" in config

    # Simulate scored papers
    papers = [
        {
            "title": "AgentGuard: Defending LLM Agents Against Prompt Injection",
            "summary": "We propose a novel framework to defend autonomous AI agents against indirect prompt injection attacks.",
            "authors": ["Alice Smith", "Bob Jones"],
            "arxiv_id": "2403.99999",
            "url": "https://arxiv.org/abs/2403.99999",
            "pdf_url": "https://arxiv.org/pdf/2403.99999",
            "categories": ["cs.AI", "cs.CR"],
            "published_date": datetime.now(),
            "source": "arxiv",
        },
    ]

    scored = filter_and_score_papers(papers, config)
    assert len(scored) > 0
    assert scored[0]["scores"]["recommendation"] > 0

    # Add mock LLM summary
    scored[0]["one_line_summary"] = "A defense framework against prompt injection in AI agents."

    # Format digest
    digest = format_digest_page(scored, "2026-03-04", len(scored))
    assert "AgentGuard" in digest
    assert "2026-03-04" in digest

    # Format detailed page
    analysis = {
        "key_contributions": ["Novel defense framework", "Benchmark dataset"],
        "method_overview": "The method uses a filter layer...",
        "results_impact": "Reduces attack success rate by 90%.",
        "relevance": "Critical for deploying safe AI agents.",
    }
    detailed = format_detailed_page(scored[0], analysis, [])
    assert "AgentGuard" in detailed
    assert "Novel defense framework" in detailed

    # Verify ar5iv URL
    assert "2403.99999" in build_ar5iv_url("2403.99999")
```

**Step 2: Run test**

```bash
uv run pytest tests/test_integration.py -v
```

Expected: PASS

**Step 3: Commit**

```bash
git add tests/test_integration.py
git commit -m "test: add integration test for full pipeline"
```

---

## Task 8: Create "Daily Papers" Container Page in Notion

**Step 1: Use Notion MCP to create the container page**

This is a one-time setup step done interactively in Claude Code:

Use Notion MCP `create-pages`:
- Parent: `17563468-b73b-80b2-8901-fdf200d04d84` (AI Agents page)
- Title: "Daily Papers"
- Content: "Daily arXiv paper digests on AI Agents and Agent Security."

**Step 2: Record the created page ID**

Save the returned page ID to `config.yaml` under a `notion` section:

```yaml
notion:
  daily_papers_page_id: "<RETURNED_ID>"
```

**Step 3: Commit**

```bash
git add config.yaml
git commit -m "feat: add Notion Daily Papers page ID to config"
```

---

## Task 9: Live Test — Run `start my day`

**Step 1: Trigger the skill**

In Claude Code, type: `start my day`

**Step 2: Verify**

- [ ] Script runs `search_arxiv.py` successfully
- [ ] Papers are scored and ranked
- [ ] LLM generates one-line summaries for all papers
- [ ] LLM generates detailed analysis for top 3
- [ ] ar5iv images fetched (or gracefully skipped)
- [ ] Daily digest page created in Notion under Daily Papers
- [ ] 3 detailed paper pages created in Notion under Daily Papers
- [ ] Summary shown to user with links

**Step 3: Fix any issues found during live test**

**Step 4: Commit any fixes**

```bash
git add -A
git commit -m "fix: address issues found during live test"
```

---

## Summary

| Task | What | Files |
|------|------|-------|
| 1 | Project setup | `pyproject.toml`, `config.yaml` |
| 2 | Port search script | `scripts/search_arxiv.py` |
| 3 | Image URL extractor | `scripts/fetch_paper_images.py` |
| 4 | Notion page formatter | `scripts/format_notion.py` |
| 5 | start-my-day skill | `start-my-day/skill.md` |
| 6 | paper-analyze skill | `paper-analyze/skill.md` |
| 7 | Integration test | `tests/test_integration.py` |
| 8 | Notion setup | Create Daily Papers page |
| 9 | Live test | End-to-end verification |

Tasks 2-4 can be parallelized. Tasks 5-6 can be parallelized. Tasks 7-9 are sequential.
