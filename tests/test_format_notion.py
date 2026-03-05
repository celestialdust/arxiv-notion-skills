from scripts.format_notion import format_digest_page, format_detailed_page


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
