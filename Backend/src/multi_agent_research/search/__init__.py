"""Search integration package."""

from multi_agent_research.search.base import ResearchSource, SearchResult
from multi_agent_research.search.duckduckgo import DuckDuckGoSearchSource
from multi_agent_research.search.tavily import TavilySearchSource
from multi_agent_research.search.mock import MockSearchSource
from multi_agent_research.search.factory import get_research_source, CompositeResearchSource

__all__ = [
    "ResearchSource",
    "SearchResult",
    "DuckDuckGoSearchSource",
    "TavilySearchSource",
    "MockSearchSource",
    "CompositeResearchSource",
    "get_research_source",
]
