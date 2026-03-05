# arxiv-notion-skills

> Claude Code skills for automated daily arXiv paper discovery, multi-dimensional scoring, LLM-powered analysis, and Notion integration.

## Introduction

A collection of [Claude Code](https://docs.anthropic.com/en/docs/claude-code) skills that automate research paper workflows. Search arXiv and Semantic Scholar for papers on **AI Agents** and **Agent Security**, score and rank them, generate summaries and deep analyses with Claude, and push structured notes to Notion — all from a single `/start-my-day` command.

## Features

### Daily Paper Recommendations
- Hybrid search across arXiv (last 30 days) and Semantic Scholar (past year trending)
- Multi-dimensional scoring: relevance (40%), popularity (30%), recency (20%), quality (10%)
- Configurable research domains, keywords, and arXiv categories

### Deep Paper Analysis
- LLM-generated one-line summaries for all top papers
- Detailed analysis for top 3: key contributions, method overview, results & impact, relevance assessment
- Standalone `/paper-analyze` skill for on-demand deep dives into any paper

### Paper Image Extraction
- Automatic figure extraction from [ar5iv](https://ar5iv.labs.arxiv.org) HTML renders
- Graceful fallback to PDF links when ar5iv is unavailable

### Notion Integration
- Creates a daily digest page with scored paper rankings
- Creates individual detailed pages for top papers
- Organized under a "Daily Papers" container page
- Duplicate detection prevents re-creating existing digests

## Directory Structure

```
arxiv-notion-skills/
├── start-my-day/           # Main daily pipeline skill
│   ├── skill.md            # Skill definition & workflow
│   └── scripts/
│       └── search_arxiv.py # arXiv + Semantic Scholar search & scoring
├── paper-analyze/          # Deep analysis skill for individual papers
│   ├── skill.md
│   └── scripts/
│       └── format_notion.py # Notion page formatting (digest + detailed)
├── extract-paper-images/   # Image extraction skill
│   ├── skill.md
│   └── scripts/
│       └── fetch_paper_images.py # ar5iv HTML image scraper
├── tests/                  # Test suite (pytest)
│   ├── test_search_arxiv.py
│   ├── test_format_notion.py
│   ├── test_fetch_paper_images.py
│   └── test_integration.py
├── config.example.yaml     # Template config (copy to config.yaml)
├── conftest.py             # Test path setup for hyphenated skill dirs
├── pyproject.toml          # Project metadata & dependencies
└── docs/
    └── plans/              # Design docs
```

## Prerequisites

- **Python** >= 3.11
- **[uv](https://docs.astral.sh/uv/)** — Python package manager
- **[Claude Code](https://docs.anthropic.com/en/docs/claude-code)** — Anthropic's CLI
- **Notion MCP** — Connected via Claude Code for page creation

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/celestialdust/arxiv-notion-skills.git
cd arxiv-notion-skills
```

### 2. Install dependencies

```bash
uv sync
```

### 3. Configure

Copy the example config and fill in your Notion page IDs:

```bash
cp config.example.yaml config.yaml
```

Edit `config.yaml`:

```yaml
notion:
  ai_agents_page_id: "your-ai-agents-page-id"
  daily_papers_page_id: "your-daily-papers-page-id"
```

### 4. Install as global Claude Code command (optional)

To make `/start-my-day` available from any project:

```bash
cp .claude/commands/start-my-day.md ~/.claude/commands/start-my-day.md
```

Update the paths in the copied file to point to your clone location.

## Usage

### Daily Paper Digest

From the project directory in Claude Code:

```
/start-my-day
```

Or with a specific date:

```
/start-my-day 2026-03-01
```

This will:
1. Search arXiv and Semantic Scholar for relevant papers
2. Score and rank them across 4 dimensions
3. Generate LLM summaries for all top papers
4. Create detailed analyses for the top 3
5. Fetch paper figures from ar5iv
6. Push a digest page + 3 detailed pages to Notion

### Analyze a Specific Paper

```
/paper-analyze 2403.12345
```

### Extract Paper Images

```
/extract-paper-images 2403.12345
```

## Scoring System

| Dimension | Weight | Description |
|-----------|--------|-------------|
| Relevance | 40% | Keyword matches in title/abstract, category alignment |
| Popularity | 30% | Semantic Scholar citation count and influence score |
| Recency | 20% | Publication date proximity (newer = higher) |
| Quality | 10% | Abstract indicators (novel, SOTA, benchmark, etc.) |

## Configuration

### Research Domains

Define domains in `config.yaml` with keywords and arXiv categories:

```yaml
research_domains:
  "AI Agents":
    keywords:
      - "AI agent"
      - "multi-agent"
      - "tool use"
    arxiv_categories:
      - "cs.AI"
      - "cs.MA"
    priority: 5
```

### Excluded Keywords

Filter out unwanted paper types:

```yaml
excluded_keywords:
  - "survey"
  - "review"
  - "3D"
```

## Running Tests

```bash
uv run pytest tests/ -v
```

## How It Works

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│  arXiv API  │────>│              │     │   Claude     │
└─────────────┘     │  Search &    │────>│   LLM       │
┌─────────────┐     │  Score       │     │  Summaries  │
│  Semantic   │────>│  Pipeline    │     └──────┬──────┘
│  Scholar    │     └──────────────┘            │
└─────────────┘                                 v
                    ┌──────────────┐     ┌─────────────┐
                    │   ar5iv      │────>│   Notion    │
                    │   Images     │     │   Pages     │
                    └──────────────┘     └─────────────┘
```

1. **Search**: Query arXiv API (last 30 days) and Semantic Scholar (past year trending) with configured keywords
2. **Score**: Apply multi-dimensional scoring with configurable weights
3. **Summarize**: Claude generates one-line summaries for all papers, detailed analyses for top 3
4. **Extract**: Fetch figure images from ar5iv HTML renders
5. **Publish**: Create structured Notion pages via MCP integration

## Rate Limiting

- **arXiv API**: 3 retries with exponential backoff on failure
- **Semantic Scholar API**: 10s inter-request interval, exponential backoff on 429 (30s base, up to 4 retries)

## License

MIT

## Acknowledgments

- Inspired by [evil-read-arxiv](https://github.com/juliye2025/evil-read-arxiv)
- Built with [Claude Code](https://docs.anthropic.com/en/docs/claude-code) and [Notion MCP](https://www.npmjs.com/package/@anthropic-ai/notion-mcp-server)
