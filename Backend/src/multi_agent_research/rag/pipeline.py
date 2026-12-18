"""Complete Report-Focused Hybrid RAG Pipeline combining Qdrant, BM25, RRF, and Contextual Expansion."""

from __future__ import annotations

import logging
import os
from typing import Dict, List, Optional
from multi_agent_research.config import AppConfig
from multi_agent_research.llm.base import EmbeddingClient
from multi_agent_research.models import EvidencePassage, ReportChunk, RetrievedEvidencePackage
from multi_agent_research.rag.chunker import MarkdownChunker
from multi_agent_research.rag.context_expander import ContextExpander
from multi_agent_research.rag.keyword_search import BM25KeywordSearch
from multi_agent_research.rag.markdown_parser import MarkdownParser, MarkdownSection
from multi_agent_research.rag.rrf import reciprocal_rank_fusion
from multi_agent_research.rag.vector_store import QdrantVectorStore

logger = logging.getLogger(__name__)


class ReportRAGPipeline:
    """Manages the full RAG lifecycle over generated Markdown reports."""

    def __init__(self, config: AppConfig, embedding_client: EmbeddingClient):
        self.config = config
        self.embedding_client = embedding_client
        self.parser = MarkdownParser()
        self.chunker = MarkdownChunker(
            chunk_size=config.rag_chunk_size,
            chunk_overlap=config.rag_chunk_overlap,
        )
        self.vector_store = QdrantVectorStore(config, embedding_client)
        self.expander = ContextExpander(max_context_size_tokens=config.max_context_size_tokens)

        # In-memory stores per report_id for BM25 and contextual expansions
        self._bm25_indices: Dict[str, BM25KeywordSearch] = {}
        self._chunks_by_report: Dict[str, List[ReportChunk]] = {}
        self._sections_by_report: Dict[str, List[MarkdownSection]] = {}

    def index_report(self, markdown_input: str, report_id: str) -> List[ReportChunk]:
        """Parses, chunks, and indexes a Markdown report into Qdrant and BM25."""
        if os.path.isfile(markdown_input):
            with open(markdown_input, "r", encoding="utf-8") as f:
                content = f.read()
        else:
            content = markdown_input

        sections = self.parser.parse(content)
        chunks = self.chunker.chunk_sections(sections, report_id)

        # 1. Index in Qdrant (vector store)
        self.vector_store.index_chunks(chunks, report_id)

        # 2. Build BM25 index (keyword store)
        self._bm25_indices[report_id] = BM25KeywordSearch(chunks)
        self._chunks_by_report[report_id] = chunks
        self._sections_by_report[report_id] = sections

        logger.info(
            "Successfully indexed report '%s': %d sections, %d chunks",
            report_id,
            len(sections),
            len(chunks),
        )
        return chunks

    def search(
        self,
        query: str,
        report_id: str,
        original_problem: str,
        retrieval_objective: Optional[str] = None,
        top_k: Optional[int] = None,
    ) -> RetrievedEvidencePackage:
        """Executes hybrid retrieval (Qdrant semantic + BM25 keyword) with RRF and context expansion.
        
        Args:
            query: The specific search query.
            report_id: Target report run identifier.
            original_problem: The preserved user research problem statement.
            retrieval_objective: Contextual goal for this retrieval operation.
            top_k: Number of fused results to return.
        """
        k_val = top_k or self.config.rag_fused_top_k
        obj = retrieval_objective or f"Investigate '{query}' in relation to problem: {original_problem}"

        # 1. Semantic search
        semantic_results = self.vector_store.search(
            query=query,
            report_id=report_id,
            top_k=self.config.rag_semantic_top_k,
        )

        # 2. Keyword search
        bm25_index = self._bm25_indices.get(report_id)
        if bm25_index:
            keyword_results = bm25_index.search(
                query=query,
                top_k=self.config.rag_keyword_top_k,
            )
        else:
            keyword_results = []

        # 3. Reciprocal Rank Fusion
        fused_candidates = reciprocal_rank_fusion(
            semantic_results=semantic_results,
            keyword_results=keyword_results,
            k=self.config.rrf_k,
            top_k=k_val,
        )

        # 4. Contextual expansion
        all_chunks = self._chunks_by_report.get(report_id, [])
        all_sections = self._sections_by_report.get(report_id, [])
        passages = self.expander.expand_candidates(
            candidates=fused_candidates,
            all_chunks=all_chunks,
            sections=all_sections,
        )

        provenance = (
            f"Hybrid RAG execution for report '{report_id}': "
            f"{len(semantic_results)} semantic hits, {len(keyword_results)} keyword hits, "
            f"{len(passages)} fused & expanded passages."
        )

        return RetrievedEvidencePackage(
            original_problem_statement=original_problem,
            report_id=report_id,
            retrieval_objective=obj,
            search_queries=[query],
            passages=passages,
            is_sufficient=len(passages) > 0,
            provenance_summary=provenance,
        )
