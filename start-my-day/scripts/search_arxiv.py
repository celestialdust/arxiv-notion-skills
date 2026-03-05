#!/usr/bin/env python3
"""
arXiv + Semantic Scholar hybrid paper search script
Searches recent and trending papers on AI Agents and Agent Security
"""

import xml.etree.ElementTree as ET
import json
import re
import os
import sys
import time
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
import urllib.request
import urllib.parse

logger = logging.getLogger(__name__)

try:
    import requests

    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False
    logger.warning("requests library not found, using urllib for Semantic Scholar API")

# ---------------------------------------------------------------------------
# API configuration
# ---------------------------------------------------------------------------
ARXIV_NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "arxiv": "http://arxiv.org/schemas/atom",
}

SEMANTIC_SCHOLAR_API_URL = "https://api.semanticscholar.org/graph/v1/paper/search"
SEMANTIC_SCHOLAR_FIELDS = "title,abstract,publicationDate,citationCount,influentialCitationCount,url,authors,externalIds"

ARXIV_CATEGORY_KEYWORDS = {
    "cs.AI": "artificial intelligence AI agent",
    "cs.MA": "multi-agent systems autonomous agents",
    "cs.CR": "security adversarial jailbreak prompt injection",
}

# ---------------------------------------------------------------------------
# Scoring constants
# ---------------------------------------------------------------------------

SCORE_MAX = 3.0

RELEVANCE_TITLE_KEYWORD_BOOST = 0.5
RELEVANCE_SUMMARY_KEYWORD_BOOST = 0.3
RELEVANCE_CATEGORY_MATCH_BOOST = 1.0

RECENCY_THRESHOLDS = [
    (30, 3.0),
    (90, 2.0),
    (180, 1.0),
]
RECENCY_DEFAULT = 0.0

POPULARITY_INFLUENTIAL_CITATION_FULL_SCORE = 100

WEIGHTS_NORMAL = {
    "relevance": 0.40,
    "recency": 0.20,
    "popularity": 0.30,
    "quality": 0.10,
}
WEIGHTS_HOT = {
    "relevance": 0.35,
    "recency": 0.10,
    "popularity": 0.45,
    "quality": 0.10,
}

S2_RATE_LIMIT_BASE_WAIT = 30
S2_CATEGORY_REQUEST_INTERVAL = 10
S2_MAX_RETRIES = 4


def load_research_config(config_path: str) -> Dict:
    """Load research interest configuration from a YAML file."""
    import yaml

    try:
        with open(config_path, "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)
        return config
    except Exception as e:
        logger.error("Error loading config: %s", e)
        return {
            "research_domains": {
                "AI Agents": {
                    "keywords": [
                        "AI agent",
                        "LLM agent",
                        "multi-agent",
                        "autonomous agent",
                        "tool use",
                        "function calling",
                    ],
                    "arxiv_categories": ["cs.AI", "cs.MA"],
                    "priority": 5,
                }
            },
            "excluded_keywords": ["survey", "review", "3D"],
        }


def calculate_date_windows(
    target_date: Optional[datetime] = None,
) -> Tuple[datetime, datetime, datetime, datetime]:
    """
    Calculate two time windows: last 30 days and past year (excluding last 30 days).

    Returns:
        (window_30d_start, window_30d_end, window_1y_start, window_1y_end)
    """
    if target_date is None:
        target_date = datetime.now()

    window_30d_start = target_date - timedelta(days=30)
    window_30d_end = target_date

    window_1y_start = target_date - timedelta(days=365)
    window_1y_end = target_date - timedelta(days=31)

    return window_30d_start, window_30d_end, window_1y_start, window_1y_end


def search_arxiv_by_date_range(
    categories: List[str],
    start_date: datetime,
    end_date: datetime,
    max_results: int = 200,
    max_retries: int = 3,
) -> List[Dict]:
    """Search arXiv API for papers in the given date range."""
    category_query = "+OR+".join([f"cat:{cat}" for cat in categories])
    date_query = f"submittedDate:[{start_date.strftime('%Y%m%d')}0000+TO+{end_date.strftime('%Y%m%d')}2359]"
    full_query = f"({category_query})+AND+{date_query}"

    url = (
        f"https://export.arxiv.org/api/query?"
        f"search_query={full_query}&"
        f"max_results={max_results}&"
        f"sortBy=submittedDate&"
        f"sortOrder=descending"
    )

    logger.info(
        "[arXiv] Searching papers from %s to %s", start_date.date(), end_date.date()
    )
    logger.debug("[arXiv] URL: %s...", url[:120])

    for attempt in range(max_retries):
        try:
            with urllib.request.urlopen(url, timeout=60) as response:
                xml_content = response.read().decode("utf-8")
                papers = parse_arxiv_xml(xml_content)
                logger.info("[arXiv] Found %d papers", len(papers))
                return papers
        except Exception as e:
            logger.warning(
                "[arXiv] Error (attempt %d/%d): %s", attempt + 1, max_retries, e
            )
            if attempt < max_retries - 1:
                wait_time = (2**attempt) * 2
                logger.info("[arXiv] Retrying in %d seconds...", wait_time)
                time.sleep(wait_time)
            else:
                logger.error("[arXiv] Failed after %d attempts", max_retries)
                return []

    return []


def search_semantic_scholar_hot_papers(
    query: str,
    start_date: datetime,
    end_date: datetime,
    top_k: int = 20,
    max_retries: int = S2_MAX_RETRIES,
) -> List[Dict]:
    """Search Semantic Scholar for high-impact papers in the given time range."""
    date_range = f"{start_date.strftime('%Y-%m-%d')}:{end_date.strftime('%Y-%m-%d')}"

    params = {
        "query": query,
        "publicationDateOrYear": date_range,
        "limit": 100,
        "fields": SEMANTIC_SCHOLAR_FIELDS,
    }

    headers = {"User-Agent": "StartMyDay-PaperFetcher/1.0"}

    logger.info(
        "[S2] Searching hot papers from %s to %s", start_date.date(), end_date.date()
    )
    logger.info("[S2] Query: '%s'", query)

    for attempt in range(max_retries):
        try:
            if HAS_REQUESTS:
                response = requests.get(
                    SEMANTIC_SCHOLAR_API_URL, params=params, headers=headers, timeout=15
                )
                response.raise_for_status()
                data = response.json()
            else:
                query_string = urllib.parse.urlencode(params)
                url = f"{SEMANTIC_SCHOLAR_API_URL}?{query_string}"
                req = urllib.request.Request(url, headers=headers)
                with urllib.request.urlopen(req, timeout=15) as response:
                    data = json.loads(response.read().decode("utf-8"))

            papers = data.get("data", [])
            if not papers:
                logger.info("[S2] No papers found")
                return []

            valid_papers = []
            for p in papers:
                if not p.get("title") or not p.get("abstract"):
                    continue

                inf_cit = p.get("influentialCitationCount") or 0
                cit = p.get("citationCount") or 0

                p["influentialCitationCount"] = inf_cit
                p["citationCount"] = cit
                p["source"] = "semantic_scholar"
                p["hot_score"] = inf_cit

                valid_papers.append(p)

            sorted_papers = sorted(
                valid_papers, key=lambda x: x["influentialCitationCount"], reverse=True
            )

            logger.info(
                "[S2] Found %d valid papers, returning top %d",
                len(sorted_papers),
                top_k,
            )
            return sorted_papers[:top_k]

        except Exception as e:
            error_msg = str(e)
            logger.warning(
                "[S2] Error (attempt %d/%d): %s", attempt + 1, max_retries, e
            )

            is_rate_limit = "429" in error_msg or "Too Many Requests" in error_msg

            if attempt < max_retries - 1:
                if is_rate_limit:
                    wait_time = S2_RATE_LIMIT_BASE_WAIT * (2**attempt)
                    logger.warning(
                        "[S2] Rate limit hit. Waiting %d seconds...", wait_time
                    )
                else:
                    wait_time = (2**attempt) * 2
                    logger.info("[S2] Retrying in %d seconds...", wait_time)
                time.sleep(wait_time)
            else:
                logger.error("[S2] Failed after %d attempts", max_retries)
                return []

    return []


def search_hot_papers_from_categories(
    categories: List[str],
    start_date: datetime,
    end_date: datetime,
    top_k_per_category: int = 5,
) -> List[Dict]:
    """Search high-impact papers across multiple arXiv categories."""
    all_hot_papers = []
    seen_arxiv_ids = set()

    for category in categories:
        query = ARXIV_CATEGORY_KEYWORDS.get(category, category)

        papers = search_semantic_scholar_hot_papers(
            query=query,
            start_date=start_date,
            end_date=end_date,
            top_k=top_k_per_category,
        )

        for p in papers:
            arxiv_id = (
                p.get("externalIds", {}).get("ArXiv") if p.get("externalIds") else None
            )
            p["arxiv_id"] = arxiv_id

            if arxiv_id and arxiv_id not in seen_arxiv_ids:
                seen_arxiv_ids.add(arxiv_id)
                all_hot_papers.append(p)
            elif not arxiv_id:
                all_hot_papers.append(p)

        time.sleep(S2_CATEGORY_REQUEST_INTERVAL)

    all_hot_papers.sort(
        key=lambda x: x.get("influentialCitationCount", 0), reverse=True
    )

    return all_hot_papers


def parse_arxiv_xml(xml_content: str) -> List[Dict]:
    """Parse arXiv XML results into a list of paper dicts."""
    papers = []

    try:
        root = ET.fromstring(xml_content)

        for entry in root.findall("atom:entry", ARXIV_NS):
            paper = {}

            id_elem = entry.find("atom:id", ARXIV_NS)
            if id_elem is not None:
                paper["id"] = id_elem.text
                match = re.search(r"arXiv:(\d+\.\d+)", paper["id"])
                if match:
                    paper["arxiv_id"] = match.group(1)
                else:
                    match = re.search(r"/(\d+\.\d+)$", paper["id"])
                    if match:
                        paper["arxiv_id"] = match.group(1)

            title_elem = entry.find("atom:title", ARXIV_NS)
            if title_elem is not None:
                paper["title"] = title_elem.text.strip()

            summary_elem = entry.find("atom:summary", ARXIV_NS)
            if summary_elem is not None:
                paper["summary"] = summary_elem.text.strip()

            authors = []
            for author in entry.findall("atom:author", ARXIV_NS):
                name_elem = author.find("atom:name", ARXIV_NS)
                if name_elem is not None:
                    authors.append(name_elem.text)
            paper["authors"] = authors

            published_elem = entry.find("atom:published", ARXIV_NS)
            if published_elem is not None:
                paper["published"] = published_elem.text
                try:
                    paper["published_date"] = datetime.fromisoformat(
                        paper["published"].replace("Z", "+00:00")
                    )
                except (ValueError, TypeError):
                    paper["published_date"] = None

            updated_elem = entry.find("atom:updated", ARXIV_NS)
            if updated_elem is not None:
                paper["updated"] = updated_elem.text

            categories = []
            for category in entry.findall("atom:category", ARXIV_NS):
                term = category.get("term")
                if term:
                    categories.append(term)
            paper["categories"] = categories

            for link in entry.findall("atom:link", ARXIV_NS):
                if link.get("title") == "pdf":
                    paper["pdf_url"] = link.get("href")
                    break

            if "id" in paper:
                paper["url"] = paper["id"]

            paper["source"] = "arxiv"

            papers.append(paper)

    except ET.ParseError as e:
        logger.error("Error parsing XML: %s", e)
        raise

    return papers


def calculate_relevance_score(
    paper: Dict, domains: Dict, excluded_keywords: List[str]
) -> Tuple[float, Optional[str], List[str]]:
    """Calculate relevance score of a paper against research domains."""
    title = paper.get("title", "").lower()
    summary = (
        paper.get("summary", "").lower()
        if "summary" in paper
        else paper.get("abstract", "").lower()
    )
    categories = set(paper.get("categories", []))

    for keyword in excluded_keywords:
        if keyword.lower() in title or keyword.lower() in summary:
            return 0, None, []

    max_score = 0
    best_domain = None
    matched_keywords = []

    for domain_name, domain_config in domains.items():
        score = 0
        domain_matched_keywords = []

        keywords = domain_config.get("keywords", [])
        for keyword in keywords:
            keyword_lower = keyword.lower()
            if keyword_lower in title:
                score += RELEVANCE_TITLE_KEYWORD_BOOST
                domain_matched_keywords.append(keyword)
            elif keyword_lower in summary:
                score += RELEVANCE_SUMMARY_KEYWORD_BOOST
                domain_matched_keywords.append(keyword)

        domain_categories = domain_config.get("arxiv_categories", [])
        for cat in domain_categories:
            if cat in categories:
                score += RELEVANCE_CATEGORY_MATCH_BOOST
                domain_matched_keywords.append(cat)

        if score > max_score:
            max_score = score
            best_domain = domain_name
            matched_keywords = domain_matched_keywords

    return max_score, best_domain, matched_keywords


def calculate_recency_score(published_date: Optional[datetime]) -> float:
    """Calculate recency score based on publication date (0-3)."""
    if published_date is None:
        return 0

    now = (
        datetime.now(published_date.tzinfo) if published_date.tzinfo else datetime.now()
    )
    days_diff = (now - published_date).days

    for max_days, score in RECENCY_THRESHOLDS:
        if days_diff <= max_days:
            return score
    return RECENCY_DEFAULT


def calculate_quality_score(summary: str) -> float:
    """Infer quality score from the abstract (0-3)."""
    score = 0.0
    summary_lower = summary.lower()

    strong_innovation = [
        "state-of-the-art",
        "sota",
        "breakthrough",
        "first",
        "surpass",
        "outperform",
        "pioneering",
    ]
    weak_innovation = [
        "novel",
        "propose",
        "introduce",
        "new approach",
        "new method",
        "innovative",
    ]
    method_indicators = [
        "framework",
        "architecture",
        "algorithm",
        "mechanism",
        "pipeline",
        "end-to-end",
    ]
    quantitative_indicators = [
        "outperforms",
        "improves by",
        "achieves",
        "accuracy",
        "f1",
        "bleu",
        "rouge",
        "beats",
        "surpasses",
    ]
    experiment_indicators = [
        "experiment",
        "evaluation",
        "benchmark",
        "ablation",
        "baseline",
        "comparison",
    ]

    strong_count = sum(1 for ind in strong_innovation if ind in summary_lower)
    if strong_count >= 2:
        score += 1.0
    elif strong_count == 1:
        score += 0.7
    else:
        weak_count = sum(1 for ind in weak_innovation if ind in summary_lower)
        if weak_count > 0:
            score += 0.3

    if any(ind in summary_lower for ind in method_indicators):
        score += 0.5

    if any(ind in summary_lower for ind in quantitative_indicators):
        score += 0.8
    elif any(ind in summary_lower for ind in experiment_indicators):
        score += 0.4

    return min(score, SCORE_MAX)


def calculate_recommendation_score(
    relevance_score: float,
    recency_score: float,
    popularity_score: float,
    quality_score: float,
    is_hot_paper: bool = False,
) -> float:
    """Calculate composite recommendation score (0-10)."""
    scores = {
        "relevance": relevance_score,
        "recency": recency_score,
        "popularity": popularity_score,
        "quality": quality_score,
    }
    normalized = {k: (v / SCORE_MAX) * 10 for k, v in scores.items()}

    weights = WEIGHTS_HOT if is_hot_paper else WEIGHTS_NORMAL
    final_score = sum(normalized[k] * weights[k] for k in weights)

    return round(final_score, 2)


def filter_and_score_papers(
    papers: List[Dict],
    config: Dict,
    target_date: Optional[datetime] = None,
    is_hot_paper_batch: bool = False,
) -> List[Dict]:
    """Filter papers by relevance and compute composite scores."""
    domains = config.get("research_domains", {})
    excluded_keywords = config.get("excluded_keywords", [])

    scored_papers = []

    for paper in papers:
        relevance, matched_domain, matched_keywords = calculate_relevance_score(
            paper, domains, excluded_keywords
        )

        if relevance == 0:
            continue

        if "published_date" in paper:
            recency = calculate_recency_score(paper.get("published_date"))
        else:
            pub_date_str = paper.get("publicationDate")
            if pub_date_str:
                try:
                    pub_date = datetime.strptime(pub_date_str, "%Y-%m-%d")
                    recency = calculate_recency_score(pub_date)
                except (ValueError, TypeError):
                    recency = 0
            else:
                recency = 0

        if is_hot_paper_batch:
            inf_cit = paper.get("influentialCitationCount", 0)
            popularity = min(
                inf_cit / (POPULARITY_INFLUENTIAL_CITATION_FULL_SCORE / SCORE_MAX),
                SCORE_MAX,
            )
        else:
            summary = (
                paper.get("summary", "")
                if "summary" in paper
                else paper.get("abstract", "")
            )
            popularity = calculate_quality_score(summary)

        summary = (
            paper.get("summary", "")
            if "summary" in paper
            else paper.get("abstract", "")
        )
        quality = calculate_quality_score(summary)

        recommendation_score = calculate_recommendation_score(
            relevance, recency, popularity, quality, is_hot_paper_batch
        )

        paper["scores"] = {
            "relevance": round(relevance, 2),
            "recency": round(recency, 2),
            "popularity": round(popularity, 2),
            "quality": round(quality, 2),
            "recommendation": recommendation_score,
        }
        paper["matched_domain"] = matched_domain
        paper["matched_keywords"] = matched_keywords
        paper["is_hot_paper"] = is_hot_paper_batch

        scored_papers.append(paper)

    scored_papers.sort(key=lambda x: x["scores"]["recommendation"], reverse=True)

    return scored_papers


def main():
    """Main entry point."""
    import argparse

    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(script_dir)
    default_config = os.path.join(project_root, "config.yaml")

    parser = argparse.ArgumentParser(
        description="Search and filter arXiv papers with Semantic Scholar integration"
    )
    parser.add_argument(
        "--config",
        type=str,
        default=default_config,
        help="Path to research interests config file",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="arxiv_filtered.json",
        help="Output JSON file path",
    )
    parser.add_argument(
        "--max-results",
        type=int,
        default=200,
        help="Maximum number of results to fetch from arXiv",
    )
    parser.add_argument(
        "--top-n", type=int, default=10, help="Number of top papers to return"
    )
    parser.add_argument(
        "--target-date",
        type=str,
        default=None,
        help="Target date (YYYY-MM-DD) for filtering",
    )
    parser.add_argument(
        "--categories",
        type=str,
        default="cs.AI,cs.MA,cs.CR",
        help="Comma-separated list of arXiv categories",
    )
    parser.add_argument(
        "--skip-hot-papers",
        action="store_true",
        help="Skip searching hot papers from Semantic Scholar",
    )

    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
        stream=sys.stderr,
    )

    if not args.config:
        logger.error("No config file specified. Use --config argument.")
        return 1

    logger.info("Loading config from: %s", args.config)
    config = load_research_config(args.config)

    target_date = None
    if args.target_date:
        try:
            target_date = datetime.strptime(args.target_date, "%Y-%m-%d")
            logger.info("Target date: %s", args.target_date)
        except ValueError:
            logger.error("Invalid target date format: %s", args.target_date)
            return 1
    else:
        target_date = datetime.now()
        logger.info("Using current date: %s", target_date.strftime("%Y-%m-%d"))

    window_30d_start, window_30d_end, window_1y_start, window_1y_end = (
        calculate_date_windows(target_date)
    )
    logger.info("Date windows:")
    logger.info(
        "  Recent 30 days: %s to %s", window_30d_start.date(), window_30d_end.date()
    )
    logger.info(
        "  Past year (31-365 days): %s to %s",
        window_1y_start.date(),
        window_1y_end.date(),
    )

    categories = args.categories.split(",")

    all_scored_papers = []
    recent_papers = []
    hot_papers = []

    logger.info("=" * 70)
    logger.info("Step 1: Searching recent papers (last 30 days) from arXiv")
    logger.info("=" * 70)

    recent_papers = search_arxiv_by_date_range(
        categories=categories,
        start_date=window_30d_start,
        end_date=window_30d_end,
        max_results=args.max_results,
    )

    if recent_papers:
        scored_recent = filter_and_score_papers(
            papers=recent_papers,
            config=config,
            target_date=target_date,
            is_hot_paper_batch=False,
        )
        logger.info("Scored %d recent papers", len(scored_recent))
        all_scored_papers.extend(scored_recent)
    else:
        logger.warning("No recent papers found")

    if not args.skip_hot_papers:
        logger.info("=" * 70)
        logger.info("Step 2: Searching hot papers (past year) from Semantic Scholar")
        logger.info("=" * 70)

        hot_papers = search_hot_papers_from_categories(
            categories=categories,
            start_date=window_1y_start,
            end_date=window_1y_end,
            top_k_per_category=5,
        )

        if hot_papers:
            scored_hot = filter_and_score_papers(
                papers=hot_papers,
                config=config,
                target_date=target_date,
                is_hot_paper_batch=True,
            )
            logger.info("Scored %d hot papers", len(scored_hot))
            all_scored_papers.extend(scored_hot)
        else:
            logger.warning("No hot papers found from Semantic Scholar")
    else:
        logger.info("Skipping hot paper search (disabled by user)")

    logger.info("=" * 70)
    logger.info("Step 3: Merging and ranking results")
    logger.info("=" * 70)

    all_scored_papers.sort(key=lambda x: x["scores"]["recommendation"], reverse=True)

    seen_ids = set()
    unique_papers = []
    for p in all_scored_papers:
        arxiv_id = p.get("arxiv_id") or p.get("arxivId")
        if arxiv_id:
            if arxiv_id not in seen_ids:
                seen_ids.add(arxiv_id)
                unique_papers.append(p)
        else:
            title = p.get("title", "")
            if title not in seen_ids:
                seen_ids.add(title)
                unique_papers.append(p)

    logger.info("Total unique papers after deduplication: %d", len(unique_papers))

    if len(unique_papers) == 0:
        logger.warning("No papers matched the criteria!")
        return 1

    top_papers = unique_papers[: args.top_n]

    output = {
        "target_date": args.target_date or target_date.strftime("%Y-%m-%d"),
        "date_windows": {
            "recent_30d": {
                "start": window_30d_start.strftime("%Y-%m-%d"),
                "end": window_30d_end.strftime("%Y-%m-%d"),
            },
            "past_year": {
                "start": window_1y_start.strftime("%Y-%m-%d"),
                "end": window_1y_end.strftime("%Y-%m-%d"),
            },
        },
        "total_recent": len(recent_papers),
        "total_hot": len(hot_papers),
        "total_unique": len(unique_papers),
        "top_papers": top_papers,
    }

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2, default=str)

    logger.info("Results saved to: %s", args.output)
    logger.info("Top %d papers:", len(top_papers))
    for i, p in enumerate(top_papers, 1):
        hot_marker = " [HOT]" if p.get("is_hot_paper") else ""
        logger.info(
            "  %d. %s... (Score: %s)%s",
            i,
            p.get("title", "N/A")[:60],
            p["scores"]["recommendation"],
            hot_marker,
        )

    print(json.dumps(output, ensure_ascii=False, indent=2, default=str))

    return 0


if __name__ == "__main__":
    sys.exit(main())
