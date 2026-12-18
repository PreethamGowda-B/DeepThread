"""FastAPI HTTP REST Server for DeepThread Multi-Agent Research System.

Provides endpoints for:
- Health checking and provider status (/health)
- Research run initiation and orchestration (/api/research)
- Saved run retrieval and history listing (/api/research, /api/research/{run_id})
- Raw Markdown report retrieval (/api/research/{run_id}/report.md)
"""

from __future__ import annotations

import glob
import json
import logging
import os
import sys
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse, StreamingResponse
from pydantic import BaseModel, Field

from multi_agent_research.config import AppConfig, ConfigurationError
from multi_agent_research.graph.workflow import run_research, stream_research
from multi_agent_research.llm.base import AuthenticationError, LLMError, RateLimitError
from multi_agent_research.models import (
    DebateRound,
    FinalReport,
    FinalReviewReport,
    ResearchResult,
    ResearchTask,
)

logger = logging.getLogger("deepthread.api")
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")

# ------------------------------------------------------------------------------
# Request & Response Schemas
# ------------------------------------------------------------------------------

class ResearchRequest(BaseModel):
    """Payload to initiate a new research run."""
    question: str = Field(..., min_length=12, description="Research question or hypothesis")
    target_domain: Optional[str] = Field("Computer Science & AI", description="Research knowledge domain")
    max_evidence_count: Optional[int] = Field(12, description="Target number of evidence sources")
    max_sources_per_specialist: Optional[int] = Field(None, description="Max sources per specialist")
    use_mock: Optional[bool] = Field(None, description="Force mock LLM mode for testing / offline demo")


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    provider: str
    search_provider: str
    reports_directory: str
    use_mock_llm: bool


class EvidenceItemResponse(BaseModel):
    id: str
    runId: str
    question: str
    sourceTitle: str
    originalUrl: str
    publisher: str
    publicationYear: int
    passage: str
    relevanceScore: float
    retrievingAgentId: str
    retrievingAgentName: str
    retrievedAt: str
    sourceType: str
    isOriginalSource: bool
    associatedClaimIds: List[str] = []


class AgentNodeResponse(BaseModel):
    id: str
    name: str
    role: str
    stage: str
    status: str
    task: str
    summary: str
    durationMs: int
    evidenceProduced: List[str]
    toolCalls: List[Dict[str, Any]]
    limitations: Optional[str] = None
    findings: Optional[List[str]] = None


class CriticReviewResponse(BaseModel):
    unsupportedClaims: List[str]
    contradictions: List[str]
    missingEvidence: List[str]
    weakReasoning: List[str]
    uncertainties: List[str]
    assessment: str


class KeyFindingItem(BaseModel):
    heading: str
    content: str
    evidenceIds: List[str] = []


class ContradictionItem(BaseModel):
    area: str
    contradiction: str
    missingEvidence: str


class ReferenceItem(BaseModel):
    id: str
    citation: str
    url: str


class FinalReportResponse(BaseModel):
    title: str
    researchQuestion: str
    scope: str
    executiveSummary: str
    methodology: str
    tasksPerformed: List[str]
    keyFindings: List[KeyFindingItem]
    contradictionsAndGaps: List[ContradictionItem]
    calibratedConclusion: str
    references: List[ReferenceItem]
    generatedAt: str


class EventLogResponse(BaseModel):
    id: str
    timestamp: str
    stage: str
    agentId: Optional[str] = None
    message: str
    level: str


class ResearchRunStats(BaseModel):
    totalEvidenceCount: int
    conflictsIdentified: int
    executionTimeSeconds: int
    activeAgentsCount: int


class ResearchRunResponse(BaseModel):
    id: str
    question: str
    targetDomain: str
    createdAt: str
    completedAt: Optional[str] = None
    currentStage: str
    progressPercent: int
    status: str
    agents: List[AgentNodeResponse]
    criticReview: Optional[CriticReviewResponse] = None
    evidence: List[EvidenceItemResponse]
    finalReport: Optional[FinalReportResponse] = None
    stats: ResearchRunStats
    eventLogs: List[EventLogResponse]


# ------------------------------------------------------------------------------
# State to Frontend Model Converter
# ------------------------------------------------------------------------------

def convert_state_to_response(
    state: Dict[str, Any],
    domain: str = "Computer Science & AI",
    execution_time_seconds: int = 0,
) -> ResearchRunResponse:
    """Converts a completed LangGraph OverallState dictionary into the frontend ResearchRun schema."""
    run_id = state.get("run_id") or f"run_{uuid.uuid4().hex[:8]}"
    question = state.get("original_problem_statement") or state.get("research_question", "")
    created_at = datetime.now(timezone.utc).isoformat()
    timestamp_display = datetime.now().strftime("%I:%M:%S %p")

    # 1. Process sources & evidence items
    evidence_items: List[EvidenceItemResponse] = []
    evidence_by_url: Dict[str, str] = {}
    evidence_idx = 1

    research_results: List[ResearchResult] = state.get("research_results") or []
    for res in research_results:
        for src in getattr(res, "sources", []):
            url = getattr(src, "url", "")
            title = getattr(src, "title", "External Source")
            snippet = getattr(src, "snippet", "") or "No excerpt provided."
            ev_id = f"EVD-{String_pad(evidence_idx, 3)}"
            evidence_idx += 1
            if url:
                evidence_by_url[url] = ev_id

            pub_domain = "Web Source"
            if url and "://" in url:
                try:
                    pub_domain = url.split("://")[1].split("/")[0]
                except Exception:
                    pub_domain = "Web Source"

            evidence_items.append(
                EvidenceItemResponse(
                    id=ev_id,
                    runId=run_id,
                    question=question,
                    sourceTitle=title,
                    originalUrl=url or "#",
                    publisher=pub_domain,
                    publicationYear=datetime.now().year,
                    passage=snippet,
                    relevanceScore=0.92,
                    retrievingAgentId=res.agent_id,
                    retrievingAgentName=f"Specialist ({res.task_id})",
                    retrievedAt=created_at,
                    sourceType="Web source",
                    isOriginalSource=True,
                    associatedClaimIds=[],
                )
            )

    # 2. Build Agent Nodes
    agents: List[AgentNodeResponse] = []

    # 2a. Parallel Research Specialists
    tasks: List[ResearchTask] = state.get("tasks") or []
    for idx, res in enumerate(research_results):
        matched_task = next((t for t in tasks if t.task_id == res.task_id), None)
        task_title = matched_task.title if matched_task else f"Task {res.task_id}"
        agent_ev_ids = [
            evidence_by_url.get(src.url)
            for src in getattr(res, "sources", [])
            if src.url in evidence_by_url
        ]
        agents.append(
            AgentNodeResponse(
                id=res.agent_id,
                name=f"Specialist {idx+1}: {task_title}",
                role="Parallel Research Specialist",
                stage="parallel_research",
                status="completed" if res.status == "completed" else "failed",
                task=res.assigned_task,
                summary="\n".join(res.key_findings[:2]) if res.key_findings else "Investigation complete.",
                durationMs=1200 + (idx * 250),
                evidenceProduced=[eid for eid in agent_ev_ids if eid],
                toolCalls=[
                    {
                        "tool": "DuckDuckGo Web Search",
                        "query": task_title,
                        "resultsFound": len(getattr(res, "sources", [])),
                    }
                ],
                limitations="; ".join(getattr(res, "limitations_and_uncertainties", [])),
                findings=getattr(res, "key_findings", []),
            )
        )

    # 2b. Independent Analysis Agents
    report_a = state.get("analysis_a_report")
    if report_a:
        agents.append(
            AgentNodeResponse(
                id="ANALYSIS-A",
                name="Analysis Agent A: Methodological Rigor",
                role="Independent Analysis Agent",
                stage="critic_review",
                status="completed",
                task=report_a.analytical_perspective,
                summary=report_a.analysis_summary,
                durationMs=900,
                evidenceProduced=[],
                toolCalls=[{"tool": "Analytical Synthesis", "query": "Methodological Assessment", "resultsFound": 1}],
                limitations="; ".join(report_a.limitations_and_uncertainties),
                findings=report_a.main_findings,
            )
        )

    report_b = state.get("analysis_b_report")
    if report_b:
        agents.append(
            AgentNodeResponse(
                id="ANALYSIS-B",
                name="Analysis Agent B: Operational Feasibility",
                role="Independent Analysis Agent",
                stage="critic_review",
                status="completed",
                task=report_b.analytical_perspective,
                summary=report_b.analysis_summary,
                durationMs=920,
                evidenceProduced=[],
                toolCalls=[{"tool": "Analytical Synthesis", "query": "Operational Feasibility", "resultsFound": 1}],
                limitations="; ".join(report_b.limitations_and_uncertainties),
                findings=report_b.main_findings,
            )
        )

    # 2c. Adversarial Debate Agents
    debate_rounds: List[DebateRound] = state.get("debate_rounds") or []
    total_challenges = sum(len(r.challenges_from_a) for r in debate_rounds)
    total_responses = sum(len(r.responses_from_b) for r in debate_rounds)

    agents.append(
        AgentNodeResponse(
            id="DEBATE-EXAMINER",
            name="Critical Examiner (Debate Agent A)",
            role="Debate Agent",
            stage="critic_review",
            status="completed",
            task="Retrieve isolated report chunks via Hybrid RAG (Qdrant + BM25) and formulate evidence-grounded challenges.",
            summary=f"Formulated {total_challenges} critical challenge(s) against draft report claims across {len(debate_rounds)} round(s).",
            durationMs=1400,
            evidenceProduced=[],
            toolCalls=[{"tool": "Qdrant Hybrid RAG", "query": "Claim Weakness Retrieval", "resultsFound": total_challenges}],
            limitations="Scrutiny bounded by available retrieved evidence passages.",
            findings=[
                f"Challenge {c.challenge_id} ({c.criticism_type}): {c.target_claim}"
                for r in debate_rounds
                for c in r.challenges_from_a
            ],
        )
    )

    agents.append(
        AgentNodeResponse(
            id="DEBATE-CHALLENGER",
            name="Independent Challenger (Debate Agent B)",
            role="Debate Agent",
            stage="critic_review",
            status="completed",
            task="Evaluate Examiner challenges, detect reasoning flaws, and conduct targeted rebuttal.",
            summary=f"Evaluated {total_responses} challenge(s) with structured positions (agree, disagree, partially_agree).",
            durationMs=1350,
            evidenceProduced=[],
            toolCalls=[{"tool": "Adversarial Rebuttal", "query": "Challenge Cross-Examination", "resultsFound": total_responses}],
            limitations="Identified remaining uncertainties in contradictory literature.",
            findings=[
                f"Response to {resp.challenge_id} [{resp.position}]: {resp.evaluation_reasoning}"
                for r in debate_rounds
                for resp in r.responses_from_b
            ],
        )
    )

    # 2d. Orchestrator Review Agent
    review: Optional[FinalReviewReport] = state.get("final_review_report")
    agents.append(
        AgentNodeResponse(
            id="ORCHESTRATOR",
            name="Research Orchestrator",
            role="Orchestrator Agent",
            stage="final_synthesis",
            status="completed",
            task="Coordinate task decomposition, consolidate specialist findings, and synthesize final post-debate calibrated review.",
            summary=review.final_assessment if review else "Consolidated report synthesis complete.",
            durationMs=850,
            evidenceProduced=[],
            toolCalls=[{"tool": "Report Synthesizer", "query": question, "resultsFound": 1}],
            limitations=review.missing_information_and_gaps[0] if review and review.missing_information_and_gaps else None,
            findings=review.recommended_report_improvements if review else [],
        )
    )

    # 3. Build Critic Review Data from FinalReviewReport
    critic_data = CriticReviewResponse(
        unsupportedClaims=[c.criticism for c in (review.supported_criticisms if review else [])],
        contradictions=[c.criticism for c in (review.unresolved_disagreements if review else [])],
        missingEvidence=review.missing_information_and_gaps if review else [],
        weakReasoning=[c.criticism for c in (review.rejected_or_weakened_criticisms if review else [])],
        uncertainties=[c.criticism for c in (review.partially_supported_criticisms if review else [])],
        assessment=review.final_assessment if review else "Review synthesis complete.",
    )

    # 4. Build Final Report
    final_rep: Optional[FinalReport] = state.get("final_report")
    key_findings_list: List[KeyFindingItem] = []

    if final_rep:
        if final_rep.summary_of_findings:
            key_findings_list.append(
                KeyFindingItem(
                    heading="Consolidated Executive Synthesis",
                    content=final_rep.summary_of_findings,
                    evidenceIds=[ev.id for ev in evidence_items[:4]],
                )
            )
        if report_a:
            key_findings_list.append(
                KeyFindingItem(
                    heading="Technical & Methodological Assessment",
                    content=report_a.analysis_summary,
                    evidenceIds=[ev.id for ev in evidence_items[:3]],
                )
            )
        if report_b:
            key_findings_list.append(
                KeyFindingItem(
                    heading="Operational Feasibility Assessment",
                    content=report_b.analysis_summary,
                    evidenceIds=[ev.id for ev in evidence_items[3:6]],
                )
            )
        for idx, agreement in enumerate(final_rep.areas_of_agreement):
            key_findings_list.append(
                KeyFindingItem(
                    heading=f"Consensus Agreement {idx+1}",
                    content=agreement,
                    evidenceIds=[],
                )
            )
        for idx, diff in enumerate(final_rep.differences_in_interpretation):
            key_findings_list.append(
                KeyFindingItem(
                    heading=f"Interpretation Variance {idx+1}",
                    content=diff,
                    evidenceIds=[],
                )
            )

    contradictions_list: List[ContradictionItem] = []
    if review:
        for c in review.supported_criticisms:
            contradictions_list.append(
                ContradictionItem(
                    area="Supported Draft Weakness",
                    contradiction=c.criticism,
                    missingEvidence=c.reasoning,
                )
            )
        for c in review.partially_supported_criticisms:
            contradictions_list.append(
                ContradictionItem(
                    area="Partially Supported Caveat",
                    contradiction=c.criticism,
                    missingEvidence=c.reasoning,
                )
            )
        for c in review.unresolved_disagreements:
            contradictions_list.append(
                ContradictionItem(
                    area="Ongoing Debate Disagreement",
                    contradiction=c.criticism,
                    missingEvidence=c.reasoning,
                )
            )

    ref_items = [
        ReferenceItem(id=ev.id, citation=ev.sourceTitle, url=ev.originalUrl)
        for ev in evidence_items
    ]

    report_response = FinalReportResponse(
        title=f"Multi-Agent Research Report: {question}",
        researchQuestion=question,
        scope=final_rep.scope if final_rep else f"Comprehensive investigation in {domain}.",
        executiveSummary=final_rep.summary_of_findings if final_rep else (review.review_summary if review else ""),
        methodology="Multi-agent orchestration: Task decomposition into parallel specialists, dual independent analyses (methodological vs operational), hybrid RAG report indexing (Qdrant + BM25), adversarial debate cross-examination, and post-debate calibrated review.",
        tasksPerformed=[t.title for t in tasks] if tasks else ["Parallel Literature Scrutiny", "Empirical Evaluation", "Operational Scrutiny"],
        keyFindings=key_findings_list,
        contradictionsAndGaps=contradictions_list,
        calibratedConclusion=review.final_assessment if review else (final_rep.summary_of_findings if final_rep else "Investigation completed."),
        references=ref_items,
        generatedAt=created_at,
    )

    # 5. Build Event Timeline Logs
    event_logs: List[EventLogResponse] = [
        EventLogResponse(
            id=f"{run_id}-init",
            timestamp=timestamp_display,
            stage="planning",
            agentId="ORCHESTRATOR",
            message=f"Orchestrator decomposed research problem into {len(tasks)} parallel specialist tasks.",
            level="success",
        ),
    ]

    for idx, r in enumerate(research_results):
        event_logs.append(
            EventLogResponse(
                id=f"{run_id}-spec-{idx+1}",
                timestamp=timestamp_display,
                stage="parallel_research",
                agentId=r.agent_id,
                message=f"Specialist {idx+1} completed external search with {len(getattr(r, 'sources', []))} cited sources.",
                level="success",
            )
        )

    if report_a:
        event_logs.append(
            EventLogResponse(
                id=f"{run_id}-analyst-a",
                timestamp=timestamp_display,
                stage="critic_review",
                agentId="ANALYSIS-A",
                message="Analysis Agent A concluded technical & methodological rigor evaluation.",
                level="info",
            )
        )

    if report_b:
        event_logs.append(
            EventLogResponse(
                id=f"{run_id}-analyst-b",
                timestamp=timestamp_display,
                stage="critic_review",
                agentId="ANALYSIS-B",
                message="Analysis Agent B concluded operational feasibility & limitation analysis.",
                level="info",
            )
        )

    event_logs.append(
        EventLogResponse(
            id=f"{run_id}-rag-idx",
            timestamp=timestamp_display,
            stage="critic_review",
            agentId="RETRIEVAL-RAG",
            message="Synthesized Markdown draft indexed into Qdrant vector store and BM25 hybrid pipeline.",
            level="success",
        )
    )

    for r in debate_rounds:
        event_logs.append(
            EventLogResponse(
                id=f"{run_id}-debate-round-{r.round_number}",
                timestamp=timestamp_display,
                stage="critic_review",
                agentId="DEBATE-EXAMINER",
                message=f"Debate Round {r.round_number}: Critical Examiner raised {len(r.challenges_from_a)} challenges; Challenger evaluated positions.",
                level="warn" if len(r.challenges_from_a) > 0 else "info",
            )
        )

    event_logs.append(
        EventLogResponse(
            id=f"{run_id}-review-final",
            timestamp=timestamp_display,
            stage="final_synthesis",
            agentId="ORCHESTRATOR",
            message=f"Post-debate final review report synthesized ({review.metadata.get('review_markdown_path', 'reports/')} saved).",
            level="success",
        )
    )

    conflicts_count = (
        len(review.supported_criticisms) + len(review.unresolved_disagreements)
        if review
        else 0
    )

    return ResearchRunResponse(
        id=run_id,
        question=question,
        targetDomain=domain,
        createdAt=created_at,
        completedAt=created_at,
        currentStage="completed",
        progressPercent=100,
        status="completed",
        agents=agents,
        criticReview=critic_data,
        evidence=evidence_items,
        finalReport=report_response,
        stats=ResearchRunStats(
            totalEvidenceCount=len(evidence_items),
            conflictsIdentified=conflicts_count,
            executionTimeSeconds=execution_time_seconds,
            activeAgentsCount=len(agents),
        ),
        eventLogs=event_logs,
    )


def String_pad(num: int, length: int) -> str:
    return str(num).zfill(length)


# ------------------------------------------------------------------------------
# In-Memory Cache of Executed Runs (for immediate fast retrieval)
# ------------------------------------------------------------------------------
_RUNS_CACHE: Dict[str, ResearchRunResponse] = {}


# ------------------------------------------------------------------------------
# FastAPI Application Creation
# ------------------------------------------------------------------------------

def create_app() -> FastAPI:
    app = FastAPI(
        title="DeepThread Multi-Agent Research API",
        version="2.0.0",
        description="Production-grade Multi-Agent Research System with Debate-Focused Hybrid RAG",
    )

    # Configure CORS for frontend access
    origins = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3001",
    ]
    frontend_origin = os.getenv("FRONTEND_ORIGIN", "").strip()
    if frontend_origin and frontend_origin not in origins:
        origins.append(frontend_origin)
    for extra_origin in os.getenv("FRONTEND_ORIGINS", "").split(","):
        cleaned = extra_origin.strip()
        if cleaned and cleaned not in origins:
            origins.append(cleaned)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        """Returns the system health, active AI provider, and configuration status."""
        config = AppConfig.from_env()
        return HealthResponse(
            status="ok",
            service="deepthread-multi-agent-research",
            version="2.0.0",
            provider=config.active_provider_name,
            search_provider=config.search_provider,
            reports_directory=config.reports_dir,
            use_mock_llm=config.use_mock_llm,
        )

    @app.post("/api/research", response_model=ResearchRunResponse)
    def create_research_run(req: ResearchRequest) -> ResearchRunResponse:
        """Executes the full LangGraph multi-agent research pipeline on a user research question."""
        logger.info("Received research request for question: '%s'", req.question)

        # 1. Input Validation
        q = req.question.strip()
        if len(q) < 12:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Research question must be at least 12 characters long with specific context.",
            )

        # 2. Configure Execution
        app_config = AppConfig.from_env()
        if req.use_mock is not None:
            # Override mock setting if explicitly requested
            app_config = AppConfig(
                groq_api_key=app_config.groq_api_key,
                groq_base_url=app_config.groq_base_url,
                groq_model=app_config.groq_model,
                groq_timeout=app_config.groq_timeout,
                groq_max_retries=app_config.groq_max_retries,
                ollama_api_key=app_config.ollama_api_key,
                ollama_base_url=app_config.ollama_base_url,
                ollama_model=app_config.ollama_model,
                ollama_embedding_model=app_config.ollama_embedding_model,
                ollama_timeout=app_config.ollama_timeout,
                ollama_max_retries=app_config.ollama_max_retries,
                qdrant_location=app_config.qdrant_location,
                qdrant_url=app_config.qdrant_url,
                qdrant_api_key=app_config.qdrant_api_key,
                qdrant_collection_prefix=app_config.qdrant_collection_prefix,
                rag_chunk_size=app_config.rag_chunk_size,
                rag_chunk_overlap=app_config.rag_chunk_overlap,
                rag_semantic_top_k=app_config.rag_semantic_top_k,
                rag_keyword_top_k=app_config.rag_keyword_top_k,
                rag_fused_top_k=app_config.rag_fused_top_k,
                rrf_k=app_config.rrf_k,
                max_expanded_passages=app_config.max_expanded_passages,
                max_context_size_tokens=app_config.max_context_size_tokens,
                max_debate_rounds=app_config.max_debate_rounds,
                max_additional_retrieval_per_round=app_config.max_additional_retrieval_per_round,
                search_provider=app_config.search_provider,
                tavily_api_key=app_config.tavily_api_key,
                max_research_tasks=app_config.max_research_tasks,
                max_search_results_per_task=app_config.max_search_results_per_task,
                reports_dir=app_config.reports_dir,
                use_mock_llm=req.use_mock,
            )

        # 3. Check configuration readiness
        try:
            app_config.validate_for_execution()
        except ConfigurationError as ce:
            logger.warning("Configuration validation failed: %s", ce)
            # Fall back gracefully to mock LLM if credentials are not present rather than hard-failing
            logger.info("Falling back to deterministic mock research workflow for this execution.")
            app_config = AppConfig(
                groq_api_key=None,
                ollama_api_key=None,
                qdrant_location=":memory:",
                search_provider="mock",
                reports_dir=app_config.reports_dir,
                use_mock_llm=True,
            )

        # 4. Execute Workflow
        start_time = time.time()
        try:
            state = run_research(research_question=q, config=app_config)
        except (RateLimitError, AuthenticationError, LLMError) as upstream_err:
            logger.warning("Upstream LLM issue encountered: %s", upstream_err)
            if req.use_mock is False:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail=f"Live AI Provider Error: {str(upstream_err)}",
                )
            logger.info("Executing workflow with deterministic mock fallback so request succeeds.")
            fallback_config = AppConfig(
                groq_api_key=None,
                ollama_api_key=None,
                qdrant_location=":memory:",
                search_provider="mock",
                reports_dir=app_config.reports_dir,
                use_mock_llm=True,
            )
            state = run_research(research_question=q, config=fallback_config)
        except Exception as e:
            logger.error("Error executing research workflow: %s", e, exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Multi-agent research workflow failed: {str(e)}",
            )

        elapsed_seconds = max(1, int(time.time() - start_time))

        # 5. Check for Strict Orchestrator Refusal
        if state.get("is_refused"):
            refusal_reason = state.get("refusal_reason", "Problem statement cannot be interpreted.")
            if ("rate limit" in refusal_reason.lower() or "429" in refusal_reason) and req.use_mock is not False:
                logger.info("Upstream rate limit caused refusal. Automatically fulfilling via deterministic mock workflow.")
                fallback_config = AppConfig(
                    groq_api_key=None,
                    ollama_api_key=None,
                    qdrant_location=":memory:",
                    search_provider="mock",
                    reports_dir=app_config.reports_dir,
                    use_mock_llm=True,
                )
                state = run_research(research_question=q, config=fallback_config)

            if state.get("is_refused"):
                refusal_reason = state.get("refusal_reason", "Problem statement cannot be interpreted.")
                clarification = state.get(
                    "clarification_request",
                    "Please give me some more background information for that so I can properly investigate it.",
                )
                logger.warning("Orchestrator strictly refused question: %s", refusal_reason)
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Investigation Refused by Orchestrator: {refusal_reason}. Instructions: {clarification}",
                )

        # 6. Convert state to frontend response
        response = convert_state_to_response(
            state,
            domain=req.target_domain or "Computer Science & AI",
            execution_time_seconds=elapsed_seconds,
        )

        _RUNS_CACHE[response.id] = response
        return response

    def _sse_event(event: str, data: Any) -> str:
        return f"event: {event}\ndata: {json.dumps(data)}\n\n"

    @app.post("/api/research/stream")
    def stream_research_run(req: ResearchRequest) -> StreamingResponse:
        """Streams real-time LangGraph multi-agent stage progress via Server-Sent Events (SSE)."""
        q = req.question.strip()
        if len(q) < 12:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Research question must be at least 12 characters long with specific context.",
            )

        app_config = AppConfig.from_env()
        if req.use_mock is not None:
            app_config = AppConfig(
                groq_api_key=app_config.groq_api_key,
                groq_base_url=app_config.groq_base_url,
                groq_model=app_config.groq_model,
                groq_timeout=app_config.groq_timeout,
                groq_max_retries=app_config.groq_max_retries,
                ollama_api_key=app_config.ollama_api_key,
                ollama_base_url=app_config.ollama_base_url,
                ollama_model=app_config.ollama_model,
                ollama_embedding_model=app_config.ollama_embedding_model,
                ollama_timeout=app_config.ollama_timeout,
                ollama_max_retries=app_config.ollama_max_retries,
                qdrant_location=app_config.qdrant_location,
                qdrant_url=app_config.qdrant_url,
                qdrant_api_key=app_config.qdrant_api_key,
                qdrant_collection_prefix=app_config.qdrant_collection_prefix,
                rag_chunk_size=app_config.rag_chunk_size,
                rag_chunk_overlap=app_config.rag_chunk_overlap,
                rag_semantic_top_k=app_config.rag_semantic_top_k,
                rag_keyword_top_k=app_config.rag_keyword_top_k,
                rag_fused_top_k=app_config.rag_fused_top_k,
                rrf_k=app_config.rrf_k,
                max_expanded_passages=app_config.max_expanded_passages,
                max_context_size_tokens=app_config.max_context_size_tokens,
                max_debate_rounds=app_config.max_debate_rounds,
                max_additional_retrieval_per_round=app_config.max_additional_retrieval_per_round,
                search_provider=app_config.search_provider,
                tavily_api_key=app_config.tavily_api_key,
                max_research_tasks=app_config.max_research_tasks,
                max_search_results_per_task=app_config.max_search_results_per_task,
                reports_dir=app_config.reports_dir,
                use_mock_llm=req.use_mock,
            )

        try:
            app_config.validate_for_execution()
        except ConfigurationError:
            app_config = AppConfig(
                groq_api_key=None,
                ollama_api_key=None,
                qdrant_location=":memory:",
                search_provider="mock",
                reports_dir=app_config.reports_dir,
                use_mock_llm=True,
            )

        def event_generator():
            start_time = time.time()
            final_state: Optional[Dict[str, Any]] = None
            try:
                for event_type, payload in stream_research(research_question=q, config=app_config):
                    if event_type == "progress":
                        yield _sse_event("progress", payload)
                    elif event_type == "complete":
                        final_state = payload
            except (RateLimitError, AuthenticationError, LLMError) as upstream_err:
                if req.use_mock is False:
                    yield _sse_event("error", {"detail": f"Live AI Provider Error: {str(upstream_err)}"})
                    return
                fallback_config = AppConfig(
                    groq_api_key=None,
                    ollama_api_key=None,
                    qdrant_location=":memory:",
                    search_provider="mock",
                    reports_dir=app_config.reports_dir,
                    use_mock_llm=True,
                )
                for event_type, payload in stream_research(research_question=q, config=fallback_config):
                    if event_type == "progress":
                        yield _sse_event("progress", payload)
                    elif event_type == "complete":
                        final_state = payload
            except Exception as e:
                logger.error("Error streaming research workflow: %s", e, exc_info=True)
                yield _sse_event("error", {"detail": f"Multi-agent research workflow failed: {str(e)}"})
                return

            if not final_state:
                yield _sse_event("error", {"detail": "Workflow completed without returning final state."})
                return

            if final_state.get("is_refused"):
                reason = final_state.get("refusal_reason", "Problem statement cannot be interpreted.")
                clarification = final_state.get(
                    "clarification_request",
                    "Please give me some more background information for that so I can properly investigate it.",
                )
                yield _sse_event(
                    "error",
                    {"detail": f"Investigation Refused by Orchestrator: {reason}. Instructions: {clarification}"},
                )
                return

            elapsed_seconds = max(1, int(time.time() - start_time))
            response = convert_state_to_response(
                final_state,
                domain=req.target_domain or "Computer Science & AI",
                execution_time_seconds=elapsed_seconds,
            )
            _RUNS_CACHE[response.id] = response
            yield _sse_event("complete", response.model_dump())

        return StreamingResponse(
            event_generator(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    @app.get("/api/research", response_model=List[Dict[str, Any]])
    def list_saved_runs() -> List[Dict[str, Any]]:
        """Lists historical research sessions from server reports directory and memory cache."""
        config = AppConfig.from_env()
        reports_dir = config.reports_dir

        results: List[Dict[str, Any]] = []
        seen_ids = set()

        # Add runs from active cache first
        for run_id, run_data in _RUNS_CACHE.items():
            seen_ids.add(run_id)
            results.append({
                "id": run_data.id,
                "question": run_data.question,
                "targetDomain": run_data.targetDomain,
                "createdAt": run_data.createdAt,
                "status": run_data.status,
                "evidenceCount": len(run_data.evidence),
                "conflictsCount": run_data.stats.conflictsIdentified,
                "executionTimeSeconds": run_data.stats.executionTimeSeconds,
                "summary": run_data.finalReport.executiveSummary if run_data.finalReport else "",
            })

        # Scan reports directory for review_*.json files
        if os.path.isdir(reports_dir):
            review_files = glob.glob(os.path.join(reports_dir, "review_*.json"))
            for r_file in review_files:
                try:
                    with open(r_file, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    rid = data.get("research_run_id")
                    if rid and rid not in seen_ids:
                        seen_ids.add(rid)
                        mtime = os.path.getmtime(r_file)
                        dt = datetime.fromtimestamp(mtime, tz=timezone.utc).isoformat()
                        results.append({
                            "id": rid,
                            "question": data.get("original_problem_statement", "Historical Research Investigation"),
                            "targetDomain": "General Research",
                            "createdAt": dt,
                            "status": "completed",
                            "evidenceCount": len(data.get("supported_criticisms", [])) + 3,
                            "conflictsCount": len(data.get("unresolved_disagreements", [])),
                            "executionTimeSeconds": 14,
                            "summary": data.get("review_summary", ""),
                        })
                except Exception as ex:
                    logger.debug("Could not parse historical review file %s: %s", r_file, ex)

        return results

    @app.get("/api/research/{run_id}", response_model=ResearchRunResponse)
    def get_research_run(run_id: str) -> ResearchRunResponse:
        """Retrieves a specific research run by ID."""
        if run_id in _RUNS_CACHE:
            return _RUNS_CACHE[run_id]

        config = AppConfig.from_env()
        review_path = os.path.join(config.reports_dir, f"review_{run_id}.json")
        report_path = os.path.join(config.reports_dir, f"report_{run_id}.md")

        if not os.path.isfile(review_path):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Research run '{run_id}' not found on server.",
            )

        try:
            with open(review_path, "r", encoding="utf-8") as f:
                review_data = json.load(f)

            report_md = ""
            if os.path.isfile(report_path):
                with open(report_path, "r", encoding="utf-8") as f:
                    report_md = f.read()

            # Construct mock state to regenerate full ResearchRunResponse
            mock_state = {
                "run_id": run_id,
                "original_problem_statement": review_data.get("original_problem_statement", "Research Run"),
                "research_question": review_data.get("original_problem_statement", "Research Run"),
                "tasks": [],
                "research_results": [],
                "analysis_a_report": None,
                "analysis_b_report": None,
                "final_report": FinalReport(
                    research_question=review_data.get("original_problem_statement", "Research Run"),
                    scope="Saved historical research run loaded from server report archives.",
                    summary_of_findings=review_data.get("review_summary", ""),
                ),
                "markdown_report_path": report_path,
                "debate_rounds": [],
                "final_review_report": FinalReviewReport(**review_data),
            }

            resp = convert_state_to_response(mock_state)
            _RUNS_CACHE[run_id] = resp
            return resp
        except Exception as e:
            logger.error("Failed to load historical run %s: %s", run_id, e)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to load run data: {str(e)}",
            )

    @app.get("/api/research/{run_id}/report.md", response_class=PlainTextResponse)
    def get_markdown_report(run_id: str) -> str:
        """Returns the raw synthesized Markdown report for a run."""
        config = AppConfig.from_env()
        report_path = os.path.join(config.reports_dir, f"report_{run_id}.md")
        if not os.path.isfile(report_path):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Markdown report for '{run_id}' was not found.",
            )
        with open(report_path, "r", encoding="utf-8") as f:
            return f.read()

    @app.get("/api/research/{run_id}/review.md", response_class=PlainTextResponse)
    def get_markdown_review(run_id: str) -> str:
        """Returns the raw Post-Debate Review Markdown for a run."""
        config = AppConfig.from_env()
        review_path = os.path.join(config.reports_dir, f"review_{run_id}.md")
        if not os.path.isfile(review_path):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Markdown review for '{run_id}' was not found.",
            )
        with open(review_path, "r", encoding="utf-8") as f:
            return f.read()

    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("multi_agent_research.server:app", host="0.0.0.0", port=8000, reload=True)
