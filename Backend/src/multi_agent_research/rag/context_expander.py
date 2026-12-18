"""Contextual expansion module for retrieved Markdown passages."""

from __future__ import annotations

from typing import Dict, List, Optional
from multi_agent_research.models import EvidencePassage, ReportChunk
from multi_agent_research.rag.markdown_parser import MarkdownSection
from multi_agent_research.rag.rrf import FusedCandidate


class ContextExpander:
    """Expands retrieved chunks with their parent section context and adjacent chunks without whole-doc dumping."""

    def __init__(self, max_context_size_tokens: int = 3000):
        # 1 token ~= 4 characters as standard heuristic
        self.max_context_chars = max(400, max_context_size_tokens * 4)

    def expand_candidates(
        self,
        candidates: List[FusedCandidate],
        all_chunks: List[ReportChunk],
        sections: Optional[List[MarkdownSection]] = None,
    ) -> List[EvidencePassage]:
        """Expands each candidate chunk with adjacent neighboring chunks and parent section heading."""
        chunk_map: Dict[int, ReportChunk] = {c.chunk_index: c for c in all_chunks}
        passages: List[EvidencePassage] = []

        for cand in candidates:
            chunk = cand.chunk
            idx = chunk.chunk_index
            prev_chunk = chunk_map.get(idx - 1)
            next_chunk = chunk_map.get(idx + 1)

            expansion_parts: List[str] = [
                f"### [Parent Section]: {chunk.section_heading}"
            ]
            has_expanded = False

            # Add previous chunk context if available and within same section
            if prev_chunk and prev_chunk.section_heading == chunk.section_heading:
                expansion_parts.append(f"#### [Context Before]:\n{prev_chunk.content.strip()}")
                has_expanded = True

            # Core passage
            expansion_parts.append(f"#### [Core Retrieved Passage ({chunk.chunk_id})]:\n{chunk.content.strip()}")

            # Add subsequent chunk context if available and within same section
            if next_chunk and next_chunk.section_heading == chunk.section_heading:
                expansion_parts.append(f"#### [Context After]:\n{next_chunk.content.strip()}")
                has_expanded = True

            full_expanded = "\n\n".join(expansion_parts)
            # Bound expansion size
            if len(full_expanded) > self.max_context_chars:
                full_expanded = full_expanded[: self.max_context_chars] + "\n...[Context truncated to token limit]"

            source_loc = f"Section '{chunk.section_heading}', Lines {chunk.line_start}-{chunk.line_end}"

            passages.append(
                EvidencePassage(
                    chunk_id=chunk.chunk_id,
                    report_id=chunk.report_id,
                    section_heading=chunk.section_heading,
                    content=chunk.content,
                    expanded_content=full_expanded,
                    is_expanded=has_expanded,
                    semantic_rank=cand.semantic_rank,
                    keyword_rank=cand.keyword_rank,
                    rrf_score=round(cand.rrf_score, 5),
                    retrieval_method="hybrid_rrf",
                    source_location=source_loc,
                )
            )

        return passages
