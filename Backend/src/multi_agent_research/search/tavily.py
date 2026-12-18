"""Tavily search provider integration."""

from __future__ import annotations

import logging
from typing import List, Optional
import httpx

from multi_agent_research.search.base import ResearchSource, SearchResult

logger = logging.getLogger(__name__)


class TavilySearchSource(ResearchSource):
    """Retrieves live web results using the Tavily Search API."""

    def __init__(self, api_key: str, timeout: float = 15.0):
        if not api_key:
            raise ValueError("Tavily API key is required for TavilySearchSource.")
        self.api_key = api_key
        self.timeout = timeout
        self.endpoint = "https://api.tavily.com/search"

    def search(self, query: str, max_results: int = 5) -> List[SearchResult]:
        results: List[SearchResult] = []
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(
                    self.endpoint,
                    json={
                        "api_key": self.api_key,
                        "query": query,
                        "max_results": max_results,
                        "search_depth": "basic",
                        "include_answer": False,
                    },
                )
                response.raise_for_status()
                data = response.json()
                for item in data.get("results", []):
                    title = item.get("title", "").strip()
                    url = item.get("url", "").strip()
                    content = item.get("content", "").strip()
                    date = item.get("published_date")
                    if url:
                        results.append(
                            SearchResult(
                                title=title or url,
                                url=url,
                                snippet=content,
                                publication_date=date,
                                source_name="tavily",
                            )
                        )
        except Exception as e:
            logger.warning("Tavily search error for query '%s': %s", query, e)
            return []

        return results
