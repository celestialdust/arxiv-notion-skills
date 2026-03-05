"""Integration test: search papers, format output, verify Notion-ready content."""

from datetime import datetime
from scripts.search_arxiv import (
    load_research_config,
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
    scored[0]["one_line_summary"] = (
        "A defense framework against prompt injection in AI agents."
    )

    # Format digest
    digest = format_digest_page(scored, "2026-03-04", len(scored))
    assert "2026-03-04 Paper Digest" in digest
    assert "AgentGuard" in digest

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
