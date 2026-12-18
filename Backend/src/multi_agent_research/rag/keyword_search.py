"""BM25 keyword search index over report chunks using rank-bm25."""

from __future__ import annotations

import re
from typing import List, Tuple
from rank_bm25 import BM25Okapi
from multi_agent_research.models import ReportChunk


def _tokenize(text: str) -> List[str]:
    """Tokenizes text into lowercase alphanumeric terms."""
    return re.findall(r"\w+", text.lower())


class BM25KeywordSearch:
    """Keyword search engine leveraging BM25Okapi scoring."""

    def __init__(self, chunks: List[ReportChunk]):
        self.chunks = chunks
        self.corpus = [_tokenize(f"{c.section_heading} {c.content}") for c in chunks]
        if self.corpus and any(self.corpus):
            self.bm25 = BM25Okapi(self.corpus)
        else:
            self.bm25 = None

    def search(self, query: str, top_k: int = 5) -> List[Tuple[ReportChunk, int, float]]:
        """Searches the indexed chunks using BM25.
        
        Returns:
            List of (chunk, 1_based_rank, score) sorted in descending order of score.
        """
        if not self.bm25 or not self.chunks:
            return []

        tokens = _tokenize(query)
        if not tokens:
            return []

        scores = self.bm25.get_scores(tokens)
        scored_pairs = [(self.chunks[i], float(scores[i])) for i in range(len(self.chunks))]
        # Sort by score descending
        scored_pairs.sort(key=lambda x: x[1], reverse=True)

        results: List[Tuple[ReportChunk, int, float]] = []
        rank = 1
        for chunk, score in scored_pairs[:top_k]:
            if score > 0.0:  # Only return chunks with non-zero match score
                results.append((chunk, rank, score))
                rank += 1

        return results
