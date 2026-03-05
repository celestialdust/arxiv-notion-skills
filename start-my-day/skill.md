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
cd "$SKILL_DIR"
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
import sys; sys.path.insert(0, 'extract-paper-images/scripts')
from fetch_paper_images import fetch_paper_images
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
import sys; sys.path.insert(0, 'paper-analyze/scripts')
from format_notion import format_digest_page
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
import sys; sys.path.insert(0, 'paper-analyze/scripts')
from format_notion import format_detailed_page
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
