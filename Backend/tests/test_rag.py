"""Unit and integration tests for the Report-Focused Hybrid RAG Pipeline."""

import pytest
from multi_agent_research.config import AppConfig
from multi_agent_research.llm.mock_client import MockEmbeddingClient
from multi_agent_research.models import ReportChunk
from multi_agent_research.rag.chunker import MarkdownChunker
from multi_agent_research.rag.context_expander import ContextExpander
from multi_agent_research.rag.keyword_search import BM25KeywordSearch
from multi_agent_research.rag.markdown_parser import MarkdownParser
from multi_agent_research.rag.pipeline import ReportRAGPipeline
from multi_agent_research.rag.rrf import FusedCandidate, reciprocal_rank_fusion
from multi_agent_research.rag.vector_store import QdrantVectorStore


SAMPLE_MARKDOWN = """# Agricultural AI Evaluation Report

## 1. Executive Summary
Deep learning substantially enhances early foliar pathology identification in greenhouse crops.
However, controlled accuracy does not guarantee generalizability under ambient sunlight variations.

## 2. Technical Architectures
Vision transformers and convolutional networks extract localized disease features effectively.
Lightweight MobileNet architectures enable sub-50ms inference on embedded smartphone sensors.
Spectral reflectance sensors detect pre-symptomatic physiological stress before lesions appear.

## 3. Deployment Constraints
Smallholder farmers face prohibitive hardware acquisition costs for high-resolution aerial drones.
Thermal throttling in humid tropical conditions poses an unresolved hardware durability risk.
"""


def test_markdown_parser():
    """Verifies that MarkdownParser correctly identifies headings, line spans, and content."""
    parser = MarkdownParser()
    sections = parser.parse(SAMPLE_MARKDOWN)

    assert len(sections) == 3
    assert sections[0].title == "1. Executive Summary"
    assert sections[0].level == 2
    assert "Deep learning substantially enhances" in sections[0].content
    assert sections[0].line_start == 3

    assert sections[1].title == "2. Technical Architectures"
    assert "Vision transformers" in sections[1].content

    assert sections[2].title == "3. Deployment Constraints"
    assert "Smallholder farmers face" in sections[2].content


def test_markdown_chunker():
    """Verifies structure-aware chunking and stable chunk IDs."""
    parser = MarkdownParser()
    sections = parser.parse(SAMPLE_MARKDOWN)

    chunker = MarkdownChunker(chunk_size=150, chunk_overlap=30)
    chunks = chunker.chunk_sections(sections, report_id="run_test_1")

    assert len(chunks) >= 3
    for idx, c in enumerate(chunks, start=1):
        assert c.chunk_id == f"run_test_1_chunk_{idx}"
        assert c.report_id == "run_test_1"
        assert c.section_heading in ["1. Executive Summary", "2. Technical Architectures", "3. Deployment Constraints"]
        assert c.chunk_index == idx
        assert c.total_chunks == len(chunks)
        assert len(c.content) > 0


def test_bm25_keyword_search():
    """Verifies BM25 keyword matching and scoring."""
    parser = MarkdownParser()
    sections = parser.parse(SAMPLE_MARKDOWN)
    chunker = MarkdownChunker(chunk_size=300, chunk_overlap=50)
    chunks = chunker.chunk_sections(sections, report_id="run_kw_test")

    bm25 = BM25KeywordSearch(chunks)

    # Search for term in Technical Architectures
    results = bm25.search("mobilenet inference smartphone", top_k=2)
    assert len(results) > 0
    top_chunk, rank, score = results[0]
    assert rank == 1
    assert score > 0.0
    assert "mobilenet" in top_chunk.content.lower()

    # Search for non-existent term
    assert len(bm25.search("quantum teleportation", top_k=2)) == 0


def test_reciprocal_rank_fusion_math():
    """Verifies that RRF calculates 1/(k + rank) correctly across multiple result lists."""
    chunk_a = ReportChunk(
        chunk_id="c1", report_id="r1", section_heading="S1", content="Text A", chunk_index=1, total_chunks=3
    )
    chunk_b = ReportChunk(
        chunk_id="c2", report_id="r1", section_heading="S1", content="Text B", chunk_index=2, total_chunks=3
    )
    chunk_c = ReportChunk(
        chunk_id="c3", report_id="r1", section_heading="S1", content="Text C", chunk_index=3, total_chunks=3
    )

    # Chunk A is rank 1 in semantic, rank 2 in keyword
    # Chunk B is rank 2 in semantic, rank 1 in keyword
    # Chunk C is rank 3 in semantic, not in keyword
    semantic_results = [(chunk_a, 1, 0.9), (chunk_b, 2, 0.8), (chunk_c, 3, 0.7)]
    keyword_results = [(chunk_b, 1, 5.0), (chunk_a, 2, 4.0)]

    k = 60
    fused = reciprocal_rank_fusion(semantic_results, keyword_results, k=k, top_k=3)

    assert len(fused) == 3
    # chunk_a score: 1/(60+1) + 1/(60+2) = 1/61 + 1/62 = 0.016393 + 0.016129 = 0.032522
    # chunk_b score: 1/(60+2) + 1/(60+1) = identical
    # chunk_c score: 1/(60+3) = 1/63 = 0.015873
    expected_c_score = 1.0 / (k + 3)
    assert abs(fused[2].rrf_score - expected_c_score) < 1e-5
    assert fused[0].rrf_score > fused[2].rrf_score


def test_contextual_expansion():
    """Verifies that ContextExpander adds neighboring chunks and parent section heading."""
    chunks = [
        ReportChunk(
            chunk_id="c1", report_id="r1", section_heading="Methods", content="First chunk intro.", chunk_index=1, total_chunks=3
        ),
        ReportChunk(
            chunk_id="c2", report_id="r1", section_heading="Methods", content="Core targeted chunk.", chunk_index=2, total_chunks=3
        ),
        ReportChunk(
            chunk_id="c3", report_id="r1", section_heading="Methods", content="Subsequent concluding chunk.", chunk_index=3, total_chunks=3
        ),
    ]

    candidate = FusedCandidate(chunks[1])  # target c2
    candidate.semantic_rank = 1
    candidate.keyword_rank = 1
    candidate.rrf_score = 0.032

    expander = ContextExpander(max_context_size_tokens=1000)
    passages = expander.expand_candidates([candidate], all_chunks=chunks)

    assert len(passages) == 1
    p = passages[0]
    assert p.chunk_id == "c2"
    assert p.is_expanded is True
    assert "[Parent Section]: Methods" in p.expanded_content
    assert "First chunk intro." in p.expanded_content
    assert "Core targeted chunk." in p.expanded_content
    assert "Subsequent concluding chunk." in p.expanded_content


def test_report_isolation_between_runs():
    """Verifies that chunks from run_A are strictly NEVER retrieved in run_B."""
    config = AppConfig(qdrant_location=":memory:", use_mock_llm=True)
    embedder = MockEmbeddingClient()
    pipeline = ReportRAGPipeline(config, embedder)

    doc_a = "# Report A\nQuantum cryptography provides unconditional security."
    doc_b = "# Report B\nOrganic fertilization improves soil biodiversity."

    pipeline.index_report(doc_a, report_id="run_alpha")
    pipeline.index_report(doc_b, report_id="run_beta")

    # Search run_beta for quantum cryptography
    res_beta = pipeline.search(
        query="quantum cryptography",
        report_id="run_beta",
        original_problem="Investigate quantum physics",
    )

    # Chunks from run_beta should only be from Report B, never Report A
    for passage in res_beta.passages:
        assert passage.report_id == "run_beta"
        assert "cryptography" not in passage.content.lower()

    # Search run_alpha
    res_alpha = pipeline.search(
        query="quantum cryptography",
        report_id="run_alpha",
        original_problem="Investigate quantum physics",
    )
    assert len(res_alpha.passages) > 0
    assert any("cryptography" in p.content.lower() for p in res_alpha.passages)
