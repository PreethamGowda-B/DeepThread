"""Reciprocal Rank Fusion (RRF) for merging semantic and keyword search rankings."""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple
from multi_agent_research.models import ReportChunk


class FusedCandidate:
    """Represents a fused search result with scores and ranks from both retrieval methods."""

    def __init__(self, chunk: ReportChunk):
        self.chunk = chunk
        self.semantic_rank: Optional[int] = None
        self.keyword_rank: Optional[int] = None
        self.semantic_score: Optional[float] = None
        self.keyword_score: Optional[float] = None
        self.rrf_score: float = 0.0


def reciprocal_rank_fusion(
    semantic_results: List[Tuple[ReportChunk, int, float]],
    keyword_results: List[Tuple[ReportChunk, int, float]],
    k: int = 60,
    top_k: int = 5,
) -> List[FusedCandidate]:
    """Combines semantic and keyword ranked results using Reciprocal Rank Fusion.
    
    Formula:
        RRF_score(d) = sum_{m in {sem, kw}} 1.0 / (k + rank_m(d))
    
    Args:
        semantic_results: List of (chunk, 1_indexed_rank, score).
        keyword_results: List of (chunk, 1_indexed_rank, score).
        k: Smoothing constant (default 60).
        top_k: Maximum number of fused results to return.
        
    Returns:
        List of FusedCandidate sorted in descending order of rrf_score.
    """
    candidates: Dict[str, FusedCandidate] = {}

    # 1. Process semantic results
    for chunk, rank, score in semantic_results:
        cid = chunk.chunk_id
        if cid not in candidates:
            candidates[cid] = FusedCandidate(chunk)
        cand = candidates[cid]
        cand.semantic_rank = rank
        cand.semantic_score = score
        cand.rrf_score += 1.0 / (k + rank)

    # 2. Process keyword results
    for chunk, rank, score in keyword_results:
        cid = chunk.chunk_id
        if cid not in candidates:
            candidates[cid] = FusedCandidate(chunk)
        cand = candidates[cid]
        cand.keyword_rank = rank
        cand.keyword_score = score
        cand.rrf_score += 1.0 / (k + rank)

    # 3. Sort candidates by RRF score descending
    sorted_candidates = sorted(candidates.values(), key=lambda c: c.rrf_score, reverse=True)

    return sorted_candidates[:top_k]
