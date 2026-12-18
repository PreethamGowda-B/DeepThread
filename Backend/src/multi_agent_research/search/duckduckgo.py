"""DuckDuckGo Search integration for live web research."""

from __future__ import annotations

import logging
from typing import List
from ddgs import DDGS

from multi_agent_research.search.base import ResearchSource, SearchResult

logger = logging.getLogger(__name__)


class DuckDuckGoSearchSource(ResearchSource):
    """Retrieves live web results using DuckDuckGo (via ddgs)."""

    def __init__(self, timeout: int = 15):
        self.timeout = timeout

    def search(self, query: str, max_results: int = 5) -> List[SearchResult]:
        results: List[SearchResult] = []
        try:
            with DDGS(timeout=self.timeout) as ddgs:
                raw_results = list(ddgs.text(query, max_results=max_results))
                for item in raw_results:
                    title = item.get("title", "").strip()
                    url = item.get("href", "").strip()
                    snippet = item.get("body", "").strip()
                    date = item.get("published", None) or item.get("date", None)
                    if url and (title or snippet):
                        results.append(
                            SearchResult(
                                title=title or url,
                                url=url,
                                snippet=snippet,
                                publication_date=str(date) if date else None,
                                source_name="duckduckgo",
                            )
                        )
        except Exception as e:
            logger.warning("DuckDuckGo search error for query '%s': %s", query, e)
            # Re-raise or return empty list for graceful handling
            return []

        return results
