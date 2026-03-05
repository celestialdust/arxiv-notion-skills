from scripts.search_arxiv import (
    calculate_date_windows,
    calculate_relevance_score,
    calculate_recency_score,
    calculate_quality_score,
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
    high_quality = (
        "We propose a novel framework that outperforms state-of-the-art methods."
    )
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
