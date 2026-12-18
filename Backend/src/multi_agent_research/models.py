"""Structured data models for the Multi-Agent Research System with Debate-Focused Hybrid RAG.

Defines Pydantic schemas for research tasks, research findings, Markdown chunking,
evidence passages, retrieved evidence packages, debate rounds, and final review reports.
"""

from __future__ import annotations

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


# ------------------------------------------------------------------------------
# 1. External Research Models
# ------------------------------------------------------------------------------

class SourceReference(BaseModel):
    """Represents a cited external research source."""
    title: str = Field(description="Title of the source publication or web page")
    url: str = Field(description="Direct URL or permanent identifier of the source")
    snippet: Optional[str] = Field(default="", description="Relevant excerpt, summary, or quote from the source")
    publication_date: Optional[str] = Field(default=None, description="Publication date or year, if available")


class EvidenceItem(BaseModel):
    """An individual piece of evidence distinguishing sourced facts from assumptions."""
    claim: str = Field(description="The specific factual claim or evidence statement")
    source_url: Optional[str] = Field(default=None, description="URL of the source supporting this claim")
    confidence: str = Field(default="medium", description="Confidence level: 'high', 'medium', or 'low'")
    is_assumption: bool = Field(default=False, description="True if this is an unsupported inference or assumption rather than sourced evidence")


class ResearchTask(BaseModel):
    """A focused research task decomposed by the orchestrator."""
    task_id: str = Field(description="Unique task identifier, e.g., 'task_1'")
    title: str = Field(description="Short title characterizing the task")
    description: str = Field(description="Detailed objective and specific research scope")
    focus_area: str = Field(description="Domain area, e.g., 'prior_work', 'technical_methods', 'limitations'")
    suggested_queries: List[str] = Field(default_factory=list, description="Targeted web search queries to execute")


class TaskDecomposition(BaseModel):
    """Container for the orchestrator's problem interpretation and task decomposition output."""
    is_valid_problem: bool = Field(
        default=True,
        description="Set to false if the problem statement cannot be interpreted, is too vague, ambiguous, or lacks background information."
    )
    refusal_reason: Optional[str] = Field(
        default=None,
        description="Reason why the problem statement cannot be interpreted or investigated."
    )
    clarification_request: Optional[str] = Field(
        default=None,
        description="Clear prompt requesting the user to provide more background information, scope, or details."
    )
    tasks: List[ResearchTask] = Field(
        default_factory=list,
        description="List of decomposed focused research tasks (empty if is_valid_problem is false)."
    )
    rationale: str = Field(
        default="",
        description="Explanation of why these tasks were selected or why the request was refused."
    )


class ResearchResult(BaseModel):
    """Structured output returned by an individual research agent."""
    agent_id: str = Field(description="Agent identifier, e.g., 'research_agent_task_1'")
    task_id: str = Field(description="Identifier of assigned task")
    assigned_task: str = Field(description="Summary of the assigned research task")
    key_findings: List[str] = Field(default_factory=list, description="Core factual findings from the investigation")
    supporting_evidence: List[EvidenceItem] = Field(default_factory=list, description="Evidence items with sources vs assumptions")
    sources: List[SourceReference] = Field(default_factory=list, description="Sources cited during the research")
    limitations_and_uncertainties: List[str] = Field(default_factory=list, description="Unresolved issues, caveats, and data limitations identified")
    status: str = Field(default="completed", description="Task completion status: 'completed' or 'failed'")
    error_message: Optional[str] = Field(default=None, description="Error details if the task failed")


# ------------------------------------------------------------------------------
# 2. Independent Analysis & Synthesis Models
# ------------------------------------------------------------------------------

class AnalysisReport(BaseModel):
    """Structured report produced by an independent analysis agent."""
    analyst_id: str = Field(description="Analyst identifier, e.g., 'Analysis Agent 1' or 'Analysis Agent 2'")
    analytical_perspective: str = Field(description="Analytical lens applied (e.g., technical/methodological vs systemic/practical)")
    analysis_summary: str = Field(description="Executive summary of the independent analytical evaluation")
    main_findings: List[str] = Field(default_factory=list, description="Primary findings derived from the collected evidence")
    relationships_between_findings: List[str] = Field(default_factory=list, description="Identified relationships, interactions, and causal links")
    evidence_evaluations: List[str] = Field(default_factory=list, description="Critical evaluation of evidence quality, gaps, and credibility")
    limitations_and_uncertainties: List[str] = Field(default_factory=list, description="Identified limitations, uncertainties, and risks")
    unresolved_questions: List[str] = Field(default_factory=list, description="Unresolved or open questions requiring future research")


class FinalReport(BaseModel):
    """Consolidated research report synthesized by the orchestrator before RAG debate."""
    research_question: str = Field(description="Original research question submitted by the user")
    scope: str = Field(description="Scope, context, and boundaries of the research investigation")
    summary_of_findings: str = Field(description="Synthesized summary of all verified findings from parallel research")
    analysis_a_findings: List[str] = Field(default_factory=list, description="Key insights highlighted by Analysis Agent 1")
    analysis_b_findings: List[str] = Field(default_factory=list, description="Key insights highlighted by Analysis Agent 2")
    areas_of_agreement: List[str] = Field(default_factory=list, description="Points of consensus between independent analyses and evidence")
    differences_in_interpretation: List[str] = Field(default_factory=list, description="Preserved differences in interpretation, caveats, or alternative views")
    supporting_sources: List[SourceReference] = Field(default_factory=list, description="Comprehensive list of sources used across all tasks")
    limitations_and_unresolved_questions: List[str] = Field(default_factory=list, description="Critical limitations, unresolved issues, and open questions")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Metadata such as timestamp, model name, and execution task count")


# ------------------------------------------------------------------------------
# 3. Report-Focused RAG & Hybrid Retrieval Models
# ------------------------------------------------------------------------------

class ReportChunk(BaseModel):
    """Represents a retrievable chunk from the generated Markdown report."""
    chunk_id: str = Field(description="Unique, stable chunk identifier within report run")
    report_id: str = Field(description="Unique research-run identifier for report isolation")
    section_heading: str = Field(description="Parent Markdown section heading")
    content: str = Field(description="Textual content of the chunk")
    chunk_index: int = Field(description="Index of chunk in sequential report order")
    total_chunks: int = Field(description="Total chunks in this report")
    line_start: int = Field(default=0, description="Starting line in Markdown file")
    line_end: int = Field(default=0, description="Ending line in Markdown file")


class EvidencePassage(BaseModel):
    """An individual passage retrieved through hybrid RAG and context expansion."""
    chunk_id: str = Field(description="Chunk identifier")
    report_id: str = Field(description="Report identifier")
    section_heading: str = Field(description="Parent section heading in the report")
    content: str = Field(description="Original retrieved chunk content")
    expanded_content: str = Field(description="Contextually expanded content with surrounding context")
    is_expanded: bool = Field(default=False, description="Whether contextual expansion added neighbouring context")
    semantic_rank: Optional[int] = Field(default=None, description="Rank in semantic search results (1-indexed)")
    keyword_rank: Optional[int] = Field(default=None, description="Rank in keyword search results (1-indexed)")
    rrf_score: float = Field(default=0.0, description="Reciprocal Rank Fusion score")
    retrieval_method: str = Field(default="hybrid_rrf", description="Method: 'hybrid_rrf', 'semantic', 'keyword', or 'expanded'")
    source_location: str = Field(description="Human-readable citation location within the Markdown report")


class RetrievedEvidencePackage(BaseModel):
    """Structured evidence package assembled by the problem-aware Retrieval Agent."""
    original_problem_statement: str = Field(description="Preserved user research problem statement guiding retrieval")
    report_id: str = Field(description="Report / run identifier")
    retrieval_objective: str = Field(description="Specific target claim, weakness, or question investigated")
    search_queries: List[str] = Field(default_factory=list, description="Constructed search queries used for retrieval")
    passages: List[EvidencePassage] = Field(default_factory=list, description="Retrieved and context-expanded report passages")
    is_sufficient: bool = Field(default=True, description="True if evidence was found; false if report lacks relevant content")
    provenance_summary: str = Field(default="", description="Summary of retrieval operations and fusion results")


# ------------------------------------------------------------------------------
# 4. Debate Stage Models (Agent A & Agent B)
# ------------------------------------------------------------------------------

class DebateChallenge(BaseModel):
    """A critical examination point raised by Debate Agent A (Critical Examiner)."""
    challenge_id: str = Field(description="Identifier, e.g. 'challenge_1'")
    target_claim: str = Field(description="Specific claim, assumption, or conclusion in the report under scrutiny")
    criticism_type: str = Field(
        description="Type: unsupported_claim, contradiction, logical_gap, unstated_assumption, overgeneralization, missing_context"
    )
    critique_explanation: str = Field(description="Detailed explanation of the potential weakness or flaw")
    significance_to_original_problem: str = Field(description="Why this flaw matters to the user's original research objective")
    supporting_passage_ids: List[str] = Field(default_factory=list, description="Chunk IDs of retrieved passages supporting criticism")
    supporting_passages_quotes: List[str] = Field(default_factory=list, description="Direct excerpts from retrieved passages")
    confidence_level: str = Field(default="partially_supported", description="strongly_supported, partially_supported, or uncertain")
    proposed_remedy: Optional[str] = Field(default=None, description="Suggested clarification or correction to the report")


class DebateResponse(BaseModel):
    """An independent evaluation of a challenge by Debate Agent B (Independent Challenger)."""
    challenge_id: str = Field(description="ID of the challenge being evaluated")
    position: str = Field(
        description="Position: 'agree' (valid criticism), 'disagree' (faulty criticism), 'partially_agree', or 'additional_criticism'"
    )
    evaluation_reasoning: str = Field(description="Logical reasoning evaluating whether the criticism holds or is flawed")
    weaknesses_in_agent_a_reasoning: Optional[str] = Field(default=None, description="Flaws identified in Agent A's critique")
    supporting_passage_ids: List[str] = Field(default_factory=list, description="Chunk IDs supporting this evaluation")
    additional_retrieval_needed: bool = Field(default=False, description="True if existing evidence is insufficient to settle the issue")
    additional_retrieval_target: Optional[str] = Field(default=None, description="Specific question requiring additional retrieval")
    remaining_uncertainty: Optional[str] = Field(default=None, description="Unresolved uncertainties or open questions")


class DebateRound(BaseModel):
    """A complete round of debate between Agent A and Agent B."""
    round_number: int = Field(description="Current round index (1, 2, ...)")
    challenges_from_a: List[DebateChallenge] = Field(default_factory=list, description="Criticisms generated by Debate Agent A")
    responses_from_b: List[DebateResponse] = Field(default_factory=list, description="Evaluations generated by Debate Agent B")
    additional_evidence_retrieved: Optional[RetrievedEvidencePackage] = Field(default=None, description="Evidence retrieved if Agent B requested it")


class DebateFindings(BaseModel):
    """Consolidated outputs from the debate stage."""
    report_id: str = Field(description="Report / run identifier")
    rounds_completed: int = Field(description="Total rounds completed")
    termination_reason: str = Field(description="Reason debate concluded: 'max_rounds_reached', 'converged', etc.")
    rounds: List[DebateRound] = Field(default_factory=list, description="Full trace of debate rounds")
    summary_of_disagreements: List[str] = Field(default_factory=list, description="Unresolved disagreements between A and B")
    summary_of_agreements: List[str] = Field(default_factory=list, description="Points where A and B concur on report weaknesses")


# ------------------------------------------------------------------------------
# 5. Orchestrator Final Review Models
# ------------------------------------------------------------------------------

class CriticismEvaluation(BaseModel):
    """Orchestrator's assessment of an individual criticism raised during debate."""
    criticism: str = Field(description="Summary of the criticism")
    status: str = Field(
        description="Status: 'supported', 'partially_supported', 'rejected_or_weakened', 'unresolved_disagreement'"
    )
    relevant_passages: List[str] = Field(default_factory=list, description="Passages cited from the Markdown report")
    reasoning: str = Field(description="Orchestrator's assessment of why this criticism was accepted, modified, or rejected")
    significance_to_problem: str = Field(description="Significance to the original user research objective")


class FinalReviewReport(BaseModel):
    """Comprehensive post-debate review synthesized by the orchestrator, saved separately from the report."""
    research_run_id: str = Field(description="Unique research-run identifier")
    original_problem_statement: str = Field(description="Preserved user research problem statement")
    markdown_report_path: str = Field(description="Path to the original unchanged Markdown report")
    review_summary: str = Field(description="Executive summary of key issues identified during debate")
    supported_criticisms: List[CriticismEvaluation] = Field(default_factory=list, description="Substantiated report weaknesses")
    partially_supported_criticisms: List[CriticismEvaluation] = Field(default_factory=list, description="Plausible but unproven concerns")
    rejected_or_weakened_criticisms: List[CriticismEvaluation] = Field(default_factory=list, description="Criticisms refuted by evidence")
    unresolved_disagreements: List[CriticismEvaluation] = Field(default_factory=list, description="Legitimate ongoing debates")
    missing_information_and_gaps: List[str] = Field(default_factory=list, description="Omissions from the original research scope")
    recommended_report_improvements: List[str] = Field(default_factory=list, description="Actionable recommendations to improve report")
    final_assessment: str = Field(description="Overall synthesis of report validity in relation to the original problem")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Execution metrics, round counts, and timestamps")
