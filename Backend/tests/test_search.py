"""Tests for the research-source integrations."""

from multi_agent_research.search.base import SearchResult
from multi_agent_research.search.duckduckgo import DuckDuckGoSearchSource
from multi_agent_research.search.mock import MockSearchSource
from multi_agent_research.search.factory import CompositeResearchSource


def test_mock_search_returns_relevant_results():
    source = MockSearchSource()
    results = source.search("crop disease detection with artificial intelligence", max_results=3)

    assert len(results) == 3
    for r in results:
        assert isinstance(r, SearchResult)
        assert r.title
        assert r.url.startswith("http")
        assert r.snippet


def test_mock_search_custom_results():
    custom = {
        "quantum": [
            SearchResult(
                title="Quantum Biology",
                url="https://doi.org/10.1000/qb",
                snippet="Quantum effects in enzyme catalysis.",
                publication_date="2024-01-01",
            )
        ]
    }
    source = MockSearchSource(custom_results=custom)
    results = source.search("quantum mechanics", max_results=5)
    assert len(results) == 1
    assert results[0].title == "Quantum Biology"


def test_composite_search_fallback():
    class FailingSource(MockSearchSource):
        def search(self, query: str, max_results: int = 5):
            return []  # simulate failure / empty result

    primary = FailingSource()
    fallback = MockSearchSource()
    composite = CompositeResearchSource(primary=primary, fallback=fallback)

    results = composite.search("crop disease", max_results=2)
    assert len(results) == 2
    assert "Mock" in results[0].source_name or "mock" in results[0].source_name
