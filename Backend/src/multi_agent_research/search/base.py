"""Base interface for research sources."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class SearchResult:
    """Individual search result item from an external source."""
    title: str
    url: str
    snippet: str
    publication_date: Optional[str] = None
    source_name: str = "web"


class ResearchSource(ABC):
    """Abstract interface for pluggable research sources."""

    @abstractmethod
    def search(self, query: str, max_results: int = 5) -> List[SearchResult]:
        """Executes a search query and returns structured search results.
        
        Args:
            query: The search terms or research topic.
            max_results: Maximum number of search results to retrieve.
            
        Returns:
            List of SearchResult objects containing title, url, snippet, date.
        """
        pass
