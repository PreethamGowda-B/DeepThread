"""Problem-aware Retrieval Agent for querying indexed Markdown reports with problem context."""

from __future__ import annotations

import logging
from typing import Optional
from multi_agent_research.llm.base import LLMClient
from multi_agent_research.models import RetrievedEvidencePackage
from multi_agent_research.rag.pipeline import ReportRAGPipeline

logger = logging.getLogger(__name__)


class RetrievalAgent:
    """Retrieval Agent that grounds search operations in the original user research problem."""

    def __init__(self, pipeline: ReportRAGPipeline, llm: Optional[LLMClient] = None):
        self.pipeline = pipeline
        self.llm = llm

    def retrieve(
        self,
        original_problem_statement: str,
        report_id: str,
        retrieval_objective: str,
        top_k: int = 5,
    ) -> RetrievedEvidencePackage:
        """Executes problem-grounded hybrid retrieval against the Markdown report.
        
        Args:
            original_problem_statement: Preserved original research inquiry guiding the search.
            report_id: Target report run identifier.
            retrieval_objective: Specific target claim, hypothesis, or flaw to investigate.
            top_k: Maximum number of fused evidence passages.
        """
        logger.info(
            "RetrievalAgent executing query for report '%s' guided by problem: '%s'",
            report_id,
            original_problem_statement[:60],
        )

        # Formulate query incorporating both the objective and problem statement context
        combined_query = f"{retrieval_objective} (Context: {original_problem_statement})"

        evidence_package = self.pipeline.search(
            query=combined_query,
            report_id=report_id,
            original_problem=original_problem_statement,
            retrieval_objective=retrieval_objective,
            top_k=top_k,
        )

        return evidence_package
