"""Qdrant vector store client for indexing and retrieving ReportChunk embeddings."""

from __future__ import annotations

import logging
from typing import List, Optional, Tuple
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, FieldCondition, Filter, MatchValue, PointStruct, VectorParams

from multi_agent_research.config import AppConfig
from multi_agent_research.llm.base import EmbeddingClient
from multi_agent_research.models import ReportChunk

logger = logging.getLogger(__name__)


class QdrantVectorStore:
    """Manages vector indexing and cosine similarity search over report chunks via Qdrant."""

    def __init__(self, config: AppConfig, embedding_client: EmbeddingClient):
        self.config = config
        self.embedding_client = embedding_client
        self.collection_prefix = config.qdrant_collection_prefix

        # Initialize Qdrant client (:memory: or remote url)
        if config.qdrant_url:
            self.client = QdrantClient(url=config.qdrant_url, api_key=config.qdrant_api_key)
        else:
            self.client = QdrantClient(location=config.qdrant_location)

    def _get_collection_name(self, report_id: str) -> str:
        # Sanitize collection name for Qdrant (alphanumeric, underscores, hyphens)
        clean_id = report_id.replace(" ", "_").replace("-", "_")
        return f"{self.collection_prefix}{clean_id}"

    def index_chunks(self, chunks: List[ReportChunk], report_id: str) -> None:
        """Embeds and indexes report chunks into a report-isolated Qdrant collection."""
        if not chunks:
            return

        collection_name = self._get_collection_name(report_id)
        texts = [f"{c.section_heading}\n{c.content}" for c in chunks]
        embeddings = self.embedding_client.get_embeddings(texts)

        dim = len(embeddings[0]) if embeddings and embeddings[0] else self.embedding_client.embedding_dimension

        # Recreate collection if exists or create fresh
        collections = [c.name for c in self.client.get_collections().collections]
        if collection_name in collections:
            self.client.delete_collection(collection_name)

        self.client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=dim, distance=Distance.COSINE),
        )

        points = []
        for idx, (chunk, vector) in enumerate(zip(chunks, embeddings)):
            points.append(
                PointStruct(
                    id=idx + 1,
                    vector=vector,
                    payload={
                        "chunk_id": chunk.chunk_id,
                        "report_id": chunk.report_id,
                        "section_heading": chunk.section_heading,
                        "content": chunk.content,
                        "chunk_index": chunk.chunk_index,
                        "total_chunks": chunk.total_chunks,
                        "line_start": chunk.line_start,
                        "line_end": chunk.line_end,
                    },
                )
            )

        self.client.upsert(collection_name=collection_name, points=points)
        logger.info("Indexed %d chunks into Qdrant collection '%s'", len(points), collection_name)

    def search(
        self,
        query: str,
        report_id: str,
        top_k: int = 5,
    ) -> List[Tuple[ReportChunk, int, float]]:
        """Searches Qdrant for semantic matches to query within the isolated report collection.
        
        Returns:
            List of (chunk, 1_based_rank, score).
        """
        collection_name = self._get_collection_name(report_id)
        collections = [c.name for c in self.client.get_collections().collections]
        if collection_name not in collections:
            logger.warning("Qdrant collection '%s' does not exist.", collection_name)
            return []

        query_vector = self.embedding_client.get_embedding(query)
        if not query_vector:
            return []

        filter_condition = Filter(
            must=[FieldCondition(key="report_id", match=MatchValue(value=report_id))]
        )

        results: List[Tuple[ReportChunk, int, float]] = []

        # Try query_points (modern API) with fallback to search
        try:
            hits = self.client.query_points(
                collection_name=collection_name,
                query=query_vector,
                limit=top_k,
                query_filter=filter_condition,
            ).points
        except Exception:
            hits = self.client.search(
                collection_name=collection_name,
                query_vector=query_vector,
                limit=top_k,
                query_filter=filter_condition,
            )

        for rank, hit in enumerate(hits, start=1):
            payload = hit.payload or {}
            chunk = ReportChunk(
                chunk_id=payload.get("chunk_id", ""),
                report_id=payload.get("report_id", report_id),
                section_heading=payload.get("section_heading", ""),
                content=payload.get("content", ""),
                chunk_index=payload.get("chunk_index", 0),
                total_chunks=payload.get("total_chunks", 0),
                line_start=payload.get("line_start", 0),
                line_end=payload.get("line_end", 0),
            )
            score = float(hit.score) if hasattr(hit, "score") else 0.0
            results.append((chunk, rank, score))

        return results
