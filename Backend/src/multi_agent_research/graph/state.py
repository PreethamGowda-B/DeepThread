"""Graph state definitions for the LangGraph workflow with Debate-Focused Hybrid RAG."""

from __future__ import annotations

import operator
from typing import Annotated, Any, Dict, List, Optional, TypedDict
from multi_agent_research.models import (
    AnalysisReport,
    DebateChallenge,
    DebateFindings,
    DebateResponse,
    DebateRound,
    FinalReport,
    FinalReviewReport,
    ResearchResult,
    ResearchTask,
    RetrievedEvidencePackage,
)


class OverallState(TypedDict):
    """Global state flowing through the LangGraph Multi-Agent Research System."""
    # Preserved problem statement invariant
    original_problem_statement: str
    research_question: str  # Kept for backward compatibility

    run_id: str
    is_refused: bool
    refusal_reason: Optional[str]
    clarification_request: Optional[str]

    # Problem decomposition
    tasks: List[ResearchTask]

    # Parallel research results
    research_results: Annotated[List[ResearchResult], operator.add]

    # Independent analyses
    analysis_a_report: Optional[AnalysisReport]
    analysis_b_report: Optional[AnalysisReport]

    # Consolidated synthesis report
    final_report: Optional[FinalReport]
    markdown_report_path: Optional[str]

    # RAG & Retrieval
    evidence_package: Optional[RetrievedEvidencePackage]

    # Debate stage
    current_round: int
    additional_retrieval_count: int
    latest_challenges: List[DebateChallenge]
    latest_responses: List[DebateResponse]
    debate_rounds: List[DebateRound]
    debate_findings: Optional[DebateFindings]

    # Final review
    final_review_report: Optional[FinalReviewReport]

    # Execution errors
    errors: Annotated[List[str], operator.add]


class TaskState(TypedDict):
    """Sub-state passed to each parallel research agent via LangGraph Send."""
    task: ResearchTask
    original_problem_statement: str
    research_question: str
