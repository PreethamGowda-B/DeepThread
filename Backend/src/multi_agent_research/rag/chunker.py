"""Structure-aware Markdown chunker that creates indexed ReportChunk objects."""

from __future__ import annotations

import re
from typing import List
from multi_agent_research.models import ReportChunk
from multi_agent_research.rag.markdown_parser import MarkdownSection


class MarkdownChunker:
    """Splits Markdown sections into overlapping chunks while preserving document structure."""

    def __init__(self, chunk_size: int = 600, chunk_overlap: int = 100):
        self.chunk_size = max(100, chunk_size)
        self.chunk_overlap = max(0, min(chunk_overlap, chunk_size // 2))

    def chunk_sections(self, sections: List[MarkdownSection], report_id: str) -> List[ReportChunk]:
        """Converts sections into a sequential list of ReportChunk objects."""
        raw_chunks: List[ReportChunk] = []
        chunk_idx = 1

        for sec in sections:
            text = sec.content.strip()
            if not text:
                continue

            # Split into paragraphs first
            paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
            if not paragraphs:
                paragraphs = [text]

            current_chunk_parts: List[str] = []
            current_len = 0
            sec_line_span = max(1, sec.line_end - sec.line_start + 1)

            for para in paragraphs:
                para_len = len(para)
                if current_len + para_len > self.chunk_size and current_chunk_parts:
                    chunk_text = "\n\n".join(current_chunk_parts).strip()
                    raw_chunks.append(
                        ReportChunk(
                            chunk_id=f"{report_id}_chunk_{chunk_idx}",
                            report_id=report_id,
                            section_heading=sec.title,
                            content=chunk_text,
                            chunk_index=chunk_idx,
                            total_chunks=0,  # Updated after processing all chunks
                            line_start=sec.line_start,
                            line_end=sec.line_end,
                        )
                    )
                    chunk_idx += 1

                    # Retain overlap from end of current chunk
                    if self.chunk_overlap > 0 and len(chunk_text) > self.chunk_overlap:
                        overlap_text = chunk_text[-self.chunk_overlap:]
                        current_chunk_parts = [overlap_text, para]
                        current_len = len(overlap_text) + para_len
                    else:
                        current_chunk_parts = [para]
                        current_len = para_len
                else:
                    current_chunk_parts.append(para)
                    current_len += para_len

            if current_chunk_parts:
                chunk_text = "\n\n".join(current_chunk_parts).strip()
                if chunk_text:
                    raw_chunks.append(
                        ReportChunk(
                            chunk_id=f"{report_id}_chunk_{chunk_idx}",
                            report_id=report_id,
                            section_heading=sec.title,
                            content=chunk_text,
                            chunk_index=chunk_idx,
                            total_chunks=0,
                            line_start=sec.line_start,
                            line_end=sec.line_end,
                        )
                    )
                    chunk_idx += 1

        # Fallback if report was empty
        if not raw_chunks:
            raw_chunks.append(
                ReportChunk(
                    chunk_id=f"{report_id}_chunk_1",
                    report_id=report_id,
                    section_heading="Empty Report",
                    content="No content available in the report.",
                    chunk_index=1,
                    total_chunks=1,
                    line_start=1,
                    line_end=1,
                )
            )

        total = len(raw_chunks)
        # Update total_chunks across all chunks
        final_chunks: List[ReportChunk] = []
        for rc in raw_chunks:
            rc_dict = rc.model_dump()
            rc_dict["total_chunks"] = total
            final_chunks.append(ReportChunk(**rc_dict))

        return final_chunks
