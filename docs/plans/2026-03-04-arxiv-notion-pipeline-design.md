# Arxiv-to-Notion Daily Paper Pipeline — Design Doc

## Overview
A Claude Code skills-based pipeline that fetches, scores, and summarizes daily arXiv papers on AI Agents and Agent Security, then pushes them to Notion via MCP.

## Approach
**Approach 2: Claude Code Skills + Notion MCP**
- Everything runs through Claude Code with Max plan
- User triggers manually via `start my day` skill
- Notion MCP handles all writes — no separate Notion API token needed
- Claude LLM generates summaries (hybrid: all papers get one-liners, top 3 get detailed analysis)

## Architecture

```
User: "start my day"
    |
[start-my-day skill]
    |-- search_arxiv.py (arXiv + Semantic Scholar APIs)
    |-- Score & rank papers (rule-based heuristics)
    |-- Claude LLM: generate one-line summaries for all papers
    |-- Claude LLM: generate detailed analysis for top 3
    |-- Notion MCP: create daily digest page
    |-- Notion MCP: create detailed sub-pages for top 3
```

## Notion Structure

```
AI (existing)
  -> AI Agents (existing, ID: 17563468-b73b-80b2-8901-fdf200d04d84)
       -> Daily Papers (new container page)
            -> 2026-03-04 Paper Digest
            -> [Top Paper 1 Title]
            -> [Top Paper 2 Title]
            -> [Top Paper 3 Title]
            -> 2026-03-05 Paper Digest
            -> ...
```

## Components

### 1. `search_arxiv.py` (modified from evil-read-arxiv)
- Stripped of Obsidian-specific logic
- Configured for AI Agents + Agent Security domains
- Outputs JSON with scored/ranked papers
- Uses arXiv API + Semantic Scholar API (hybrid search)

### 2. `notion_writer.py` (new)
- Takes scored papers + LLM-generated summaries
- Uses Notion MCP to create pages
- Handles duplicate detection (check by arXiv ID)
- Formats content as Notion-flavored markdown

### 3. Claude Code Skill: `start-my-day` (modified from repo)
- Orchestrates the full pipeline
- Invokes Python scripts, then LLM summarization, then Notion writes

## Research Domains & Keywords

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
    arxiv_categories: ["cs.AI", "cs.MA"]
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
    arxiv_categories: ["cs.AI", "cs.CR"]
    priority: 5

excluded_keywords: ["survey", "review", "3D", "robotics"]
```

## Notion Page Templates

### Daily Digest Page

```markdown
# 2026-03-04 Paper Digest
AI Agents & Agent Security | 8 papers found

## Top Papers
1. **[Paper Title]** — Authors
   Score: 8.5 | cs.AI | [arXiv](link) | [PDF](link)
   > One-line LLM summary

2. ...
3. ...

## All Papers
| # | Title | Score | Category | Link |
|---|-------|-------|----------|------|
| 1 | ...   | 8.5   | cs.AI    | ...  |
```

### Detailed Paper Page (top 3 only)

```markdown
# Paper Title
Authors | Institution | 2026-03-01 | cs.AI
[arXiv](link) | [PDF](link)

## Abstract
Original abstract text

## Key Contributions (LLM-generated)
- Bullet points

## Method Overview (LLM-generated)
Summary with key figures:
![Figure 1](ar5iv image URL)

## Results & Impact (LLM-generated)
Key findings

## Relevance to AI Agents/Security (LLM-generated)
Why this matters for the field
```

## Images
- Use ar5iv.labs.arxiv.org HTML versions for inline figure URLs
- Embed directly in Notion pages via `![alt](url)`
- Fallback: link to PDF if HTML version unavailable

## Error Handling
- **arXiv API down**: Retry 3x with backoff, fall back to Semantic Scholar only
- **No papers found**: Create digest page with "No relevant papers today"
- **Duplicate papers**: Check by arXiv ID before creating, skip if exists
- **ar5iv images unavailable**: Fall back to PDF link
- **Notion MCP failure**: Surface error to user, don't silently fail
- **Semantic Scholar rate limiting**: 30s delay between calls

## Tech Stack
- Python 3.8+ (uv for package management)
- PyYAML, requests
- Claude Code skills framework
- Notion MCP (via Claude Code)

## Out of Scope
- Automated scheduling (user triggers manually)
- Knowledge graph
- Obsidian wikilinks
- Image extraction from PDFs (using ar5iv URLs instead)
