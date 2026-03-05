"""Extract figure image URLs from ar5iv HTML versions of arXiv papers."""

import re
import logging
from typing import List
import urllib.request

logger = logging.getLogger(__name__)

AR5IV_BASE = "https://ar5iv.labs.arxiv.org"


def build_ar5iv_url(arxiv_id: str) -> str:
    return f"{AR5IV_BASE}/html/{arxiv_id}"


def extract_ar5iv_image_urls(html: str, arxiv_id: str) -> List[str]:
    """Extract figure image URLs from ar5iv HTML content."""
    img_pattern = re.compile(r'<img[^>]+src="([^"]+)"[^>]*>', re.IGNORECASE)
    matches = img_pattern.findall(html)

    figure_urls: List[str] = []
    for src in matches:
        if any(
            skip in src.lower()
            for skip in ["icon", "logo", "mathjax", "badge", "avatar"]
        ):
            continue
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
