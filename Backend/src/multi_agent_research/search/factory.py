"""Factory for constructing configured research sources."""

from __future__ import annotations

import logging
from typing import List
from multi_agent_research.config import AppConfig
from multi_agent_research.search.base import ResearchSource, SearchResult
from multi_agent_research.search.duckduckgo import DuckDuckGoSearchSource
from multi_agent_research.search.tavily import TavilySearchSource
from multi_agent_research.search.mock import MockSearchSource

logger = logging.getLogger(__name__)


class CompositeResearchSource(ResearchSource):
    """Wraps a primary research source with an automatic fallback if primary returns nothing or fails."""

    def __init__(self, primary: ResearchSource, fallback: ResearchSource):
        self.primary = primary
        self.fallback = fallback

    def search(self, query: str, max_results: int = 5) -> List[SearchResult]:
        results = self.primary.search(query, max_results=max_results)
        if not results:
            logger.info("Primary search returned no results for '%s'; querying fallback source.", query)
            results = self.fallback.search(query, max_results=max_results)
        return results


def get_research_source(config: AppConfig) -> ResearchSource:
    """Instantiates the research source based on application configuration."""
    provider = config.search_provider.lower()

    if config.use_mock_llm or provider == "mock":
        return MockSearchSource()

    if provider == "tavily":
        if not config.tavily_api_key:
            logger.warning("TAVILY_API_KEY is not set. Falling back to DuckDuckGo.")
            return DuckDuckGoSearchSource()
        return CompositeResearchSource(
            primary=TavilySearchSource(api_key=config.tavily_api_key),
            fallback=DuckDuckGoSearchSource(),
        )

    # Default: DuckDuckGo live search with fallback to mock if rate-limited or offline
    return CompositeResearchSource(
        primary=DuckDuckGoSearchSource(),
        fallback=MockSearchSource(),
    )
