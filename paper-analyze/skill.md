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
from extract_paper_images.scripts.fetch_paper_images import fetch_paper_images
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
