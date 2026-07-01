"""
News connector — wraps NewsAPI.org.
Returns recent news articles for a given company, structured for agent synthesis.
"""
from __future__ import annotations
import logging
from datetime import datetime, timedelta, timezone
UTC = timezone.utc
from typing import Any

import httpx

from app.config import get_settings

logger = logging.getLogger(__name__)

NEWSAPI_BASE = "https://newsapi.org/v2/everything"


async def get_company_news(company_name: str, days_back: int = 60) -> dict[str, Any]:
    """
    Fetch recent news articles for a company.
    Returns up to 10 articles with title, source, date, url, and a 2-sentence summary.
    """
    settings = get_settings()
    if not settings.news_api_key:
        logger.warning("NEWS_API_KEY not configured — returning mock news")
        return _mock_news(company_name)

    from_date = (datetime.now(UTC) - timedelta(days=days_back)).strftime("%Y-%m-%d")

    params = {
        "q": f'"{company_name}"',
        "from": from_date,
        "sortBy": "relevancy",
        "pageSize": 10,
        "language": "en",
        "apiKey": settings.news_api_key,
    }

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(NEWSAPI_BASE, params=params)
            resp.raise_for_status()
            data = resp.json()

        articles = [
            {
                "title": a.get("title"),
                "source": a.get("source", {}).get("name"),
                "published_at": a.get("publishedAt"),
                "url": a.get("url"),
                "description": a.get("description"),
            }
            for a in data.get("articles", [])
            if a.get("title") and "[Removed]" not in a.get("title", "")
        ]

        return {
            "found": len(articles) > 0,
            "source": "NewsAPI",
            "company": company_name,
            "articles": articles,
        }

    except httpx.HTTPError as e:
        logger.error("News API error for %s: %s", company_name, e)
        return {"found": False, "source": "NewsAPI", "company": company_name, "articles": [], "error": str(e)}


def _mock_news(company_name: str) -> dict[str, Any]:
    return {
        "found": True,
        "source": "NewsAPI (mock)",
        "company": company_name,
        "articles": [
            {
                "title": f"{company_name} announces digital transformation initiative to modernize IT infrastructure",
                "source": "Business Wire",
                "published_at": "2025-06-01T10:00:00Z",
                "url": "https://example.com/news/1",
                "description": f"{company_name} is investing in cloud-first infrastructure modernization to reduce costs and improve operational resilience.",
            },
            {
                "title": f"{company_name} reports strong Q2 earnings, raises full-year guidance",
                "source": "Reuters",
                "published_at": "2025-05-15T14:30:00Z",
                "url": "https://example.com/news/2",
                "description": "Revenue up 8% year-over-year, driven by supply chain efficiency improvements and expanded distribution.",
            },
        ],
    }
