"""LangGraph workflow definition for the Multi-Agent Research System with Debate-Focused Hybrid RAG."""

from __future__ import annotations

import logging
import os
import uuid
from typing import Any, Dict, List, Optional
from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from multi_agent_research.agents.analyst import (
    AnalysisAgent,
    create_analysis_agent_a,
    create_analysis_agent_b,
)
from multi_agent_research.agents.debate_agents import DebateAgentA, DebateAgentB
from multi_agent_research.agents.orchestrator import OrchestratorAgent
from multi_agent_research.agents.researcher import ResearcherAgent
from multi_agent_research.agents.retrieval_agent import RetrievalAgent
from multi_agent_research.config import AppConfig
from multi_agent_research.graph.state import OverallState, TaskState
from multi_agent_research.llm.base import EmbeddingClient, LLMClient
from multi_agent_research.llm.factory import get_embedding_client, get_llm_client
from multi_agent_research.models import (
    DebateFindings,
    DebateRound,
    ResearchResult,
    ResearchTask,
)
from multi_agent_research.rag.pipeline import ReportRAGPipeline
from multi_agent_research.search.base import ResearchSource
from multi_agent_research.search.factory import get_research_source

logger = logging.getLogger(__name__)


class ResearchWorkflowBuilder:
    """Builds and compiles the complete multi-agent LangGraph workflow with Debate RAG."""

    def __init__(
        self,
        config: AppConfig,
        llm: Optional[LLMClient] = None,
        embedding_client: Optional[EmbeddingClient] = None,
        search_source: Optional[ResearchSource] = None,
        rag_pipeline: Optional[ReportRAGPipeline] = None,
    ):
        self.config = config
        self.llm = llm or get_llm_client(config)
        self.embedding_client = embedding_client or get_embedding_client(config)
        self.search_source = search_source or get_research_source(config)
        self.rag_pipeline = rag_pipeline or ReportRAGPipeline(config, self.embedding_client)

        self.orchestrator = OrchestratorAgent(self.llm)
        self.analyst_a = create_analysis_agent_a(self.llm)
        self.analyst_b = create_analysis_agent_b(self.llm)
        self.retrieval_agent = RetrievalAgent(self.rag_pipeline, self.llm)
        self.debate_agent_a = DebateAgentA(self.llm)
        self.debate_agent_b = DebateAgentB(self.llm)

    # --------------------------------------------------------------------------
    # 1. Problem Decomposition Nodes & Refusal
    # --------------------------------------------------------------------------

    def decompose_problem_node(self, state: OverallState) -> Dict[str, Any]:
        """Step 1 & 2: Orchestrator evaluates problem statement and decomposes into tasks if interpretable."""
        problem = state.get("original_problem_statement") or state["research_question"]
        logger.info("Executing decompose_problem_node for: '%s'", problem)
        try:
            decomposition = self.orchestrator.decompose_problem(
                problem, max_tasks=self.config.max_research_tasks
            )
            if not decomposition.is_valid_problem or not decomposition.tasks:
                logger.warning("Research request refused by orchestrator: %s", decomposition.refusal_reason)
                return {
                    "is_refused": True,
                    "refusal_reason": decomposition.refusal_reason,
                    "clarification_request": decomposition.clarification_request,
                    "tasks": [],
                }

            return {
                "is_refused": False,
                "refusal_reason": None,
                "clarification_request": None,
                "tasks": decomposition.tasks[: self.config.max_research_tasks],
            }
        except Exception as e:
            logger.error("Decomposition evaluation encountered unexpected error: %s", e)
            return {
                "is_refused": True,
                "refusal_reason": f"Unable to interpret problem statement due to error: {e}",
                "clarification_request": "Please give me some more background information for that so I can properly investigate it.",
                "tasks": [],
                "errors": [f"Task decomposition error: {e}"],
            }

    def route_tasks_to_researchers(self, state: OverallState):
        """Conditional routing: Halts immediately if refused, otherwise fans out tasks via Send."""
        if state.get("is_refused"):
            logger.info("Problem was refused. Routing to refusal_handler; zero research will be initiated.")
            return "refusal_handler"

        tasks = state.get("tasks", [])
        problem = state.get("original_problem_statement") or state["research_question"]

        if not tasks:
            logger.warning("No tasks found in state to route. Routing to refusal_handler.")
            return "refusal_handler"

        logger.info("Routing %d research tasks to parallel research agents.", len(tasks))
        return [
            Send(
                "research_agent_node",
                TaskState(task=task, original_problem_statement=problem, research_question=problem),
            )
            for task in tasks
        ]

    def refusal_handler_node(self, state: OverallState) -> Dict[str, Any]:
        """Executed when the orchestrator strictly refuses the request. No research is initiated."""
        logger.info("Refusal handler executed. Request refused; zero research tasks dispatched.")
        return {}

    # --------------------------------------------------------------------------
    # 2. Parallel Research Nodes
    # --------------------------------------------------------------------------

    def research_agent_node(self, task_state: TaskState) -> Dict[str, Any]:
        """Step 3: Individual research agent runs concurrently on its assigned task."""
        task = task_state["task"]
        problem = task_state.get("original_problem_statement") or task_state["research_question"]
        agent_id = f"research_agent_{task.task_id}"

        researcher = ResearcherAgent(
            agent_id=agent_id,
            llm=self.llm,
            search_source=self.search_source,
        )

        result = researcher.execute_task(
            task=task,
            research_question=problem,
            max_search_results=self.config.max_search_results_per_task,
        )

        return {"research_results": [result]}

    def validate_and_sync_research_node(self, state: OverallState) -> Dict[str, Any]:
        """Step 4: Synchronizes parallel research outputs and checks for task errors."""
        results = state.get("research_results", [])
        tasks = state.get("tasks", [])
        logger.info(
            "Synchronized %d research results (expected %d tasks).",
            len(results),
            len(tasks),
        )

        completed_count = sum(1 for r in results if r.status == "completed")
        failed_count = sum(1 for r in results if r.status == "failed")
        logger.info("Research completion status: %d completed, %d failed.", completed_count, failed_count)

        errors = []
        if failed_count > 0:
            for r in results:
                if r.status == "failed":
                    errors.append(f"Task {r.task_id} failed: {r.error_message}")

        return {"errors": errors}

    # --------------------------------------------------------------------------
    # 3. Independent Analysis Nodes
    # --------------------------------------------------------------------------

    def analysis_agent_a_node(self, state: OverallState) -> Dict[str, Any]:
        """Step 5a: Analysis Agent A independently examines collected findings."""
        problem = state.get("original_problem_statement") or state["research_question"]
        results = state.get("research_results", [])
        report_a = self.analyst_a.analyze(problem, results)
        return {"analysis_a_report": report_a}

    def analysis_agent_b_node(self, state: OverallState) -> Dict[str, Any]:
        """Step 5b: Analysis Agent B independently examines collected findings."""
        problem = state.get("original_problem_statement") or state["research_question"]
        results = state.get("research_results", [])
        report_b = self.analyst_b.analyze(problem, results)
        return {"analysis_b_report": report_b}

    # --------------------------------------------------------------------------
    # 4. Orchestrator Synthesis & Markdown Report Generation
    # --------------------------------------------------------------------------

    def consolidate_final_report_node(self, state: OverallState) -> Dict[str, Any]:
        """Step 6: Orchestrator consolidates all findings into the FinalReport."""
        problem = state.get("original_problem_statement") or state["research_question"]
        tasks = state.get("tasks", [])
        results = state.get("research_results", [])
        report_a = state["analysis_a_report"]
        report_b = state["analysis_b_report"]

        final_report = self.orchestrator.consolidate_report(
            research_question=problem,
            tasks=tasks,
            research_results=results,
            analysis_a=report_a,
            analysis_b=report_b,
        )

        return {"final_report": final_report}

    def synthesize_markdown_report_node(self, state: OverallState) -> Dict[str, Any]:
        """Step 7: Converts FinalReport into Markdown and saves to reports/report_{run_id}.md."""
        final_report = state["final_report"]
        run_id = state["run_id"]
        report_path = self.orchestrator.synthesize_markdown_report(
            final_report=final_report,
            run_id=run_id,
            output_dir=self.config.reports_dir,
        )
        return {"markdown_report_path": report_path}

    # --------------------------------------------------------------------------
    # 5. Hybrid RAG Indexing & Problem-Aware Retrieval
    # --------------------------------------------------------------------------

    def index_report_node(self, state: OverallState) -> Dict[str, Any]:
        """Step 8: Indexes the generated Markdown report into Qdrant & BM25."""
        report_path = state["markdown_report_path"]
        run_id = state["run_id"]
        self.rag_pipeline.index_report(markdown_input=report_path, report_id=run_id)
        return {}

    def initial_retrieval_node(self, state: OverallState) -> Dict[str, Any]:
        """Step 9: Retrieval Agent retrieves report passages guided by the original problem statement."""
        problem = state.get("original_problem_statement") or state["research_question"]
        run_id = state["run_id"]

        evidence_pkg = self.retrieval_agent.retrieve(
            original_problem_statement=problem,
            report_id=run_id,
            retrieval_objective="Evaluate core empirical claims, methodological validity, and key limitations",
            top_k=self.config.rag_fused_top_k,
        )

        return {
            "evidence_package": evidence_pkg,
            "current_round": 1,
            "additional_retrieval_count": 0,
            "debate_rounds": [],
        }

    # --------------------------------------------------------------------------
    # 6. Debate Stage Nodes (Agent A & Agent B)
    # --------------------------------------------------------------------------

    def debate_agent_a_node(self, state: OverallState) -> Dict[str, Any]:
        """Step 10: Debate Agent A (Critical Examiner) challenges the report with cited evidence."""
        problem = state.get("original_problem_statement") or state["research_question"]
        report_path = state["markdown_report_path"]
        evidence_pkg = state["evidence_package"]
        previous_rounds = state.get("debate_rounds", [])

        report_md = ""
        if os.path.isfile(report_path):
            with open(report_path, "r", encoding="utf-8") as f:
                report_md = f.read()

        challenges = self.debate_agent_a.generate_challenges(
            original_problem_statement=problem,
            report_markdown=report_md,
            evidence_package=evidence_pkg,
            previous_rounds=previous_rounds,
        )

        return {"latest_challenges": challenges}

    def debate_agent_b_node(self, state: OverallState) -> Dict[str, Any]:
        """Step 11: Debate Agent B (Independent Challenger) evaluates Agent A's challenges."""
        problem = state.get("original_problem_statement") or state["research_question"]
        report_path = state["markdown_report_path"]
        evidence_pkg = state["evidence_package"]
        challenges = state["latest_challenges"]
        curr_round = state["current_round"]

        report_md = ""
        if os.path.isfile(report_path):
            with open(report_path, "r", encoding="utf-8") as f:
                report_md = f.read()

        responses = self.debate_agent_b.evaluate_challenges(
            original_problem_statement=problem,
            report_markdown=report_md,
            evidence_package=evidence_pkg,
            challenges=challenges,
            round_number=curr_round,
        )

        # Record this round
        new_round = DebateRound(
            round_number=curr_round,
            challenges_from_a=challenges,
            responses_from_b=responses,
            additional_evidence_retrieved=evidence_pkg if state.get("additional_retrieval_count", 0) > 0 else None,
        )

        existing_rounds = list(state.get("debate_rounds", []))
        # Update or append
        existing_rounds = [r for r in existing_rounds if r.round_number != curr_round]
        existing_rounds.append(new_round)

        return {
            "latest_responses": responses,
            "debate_rounds": existing_rounds,
        }

    def check_debate_continuation(self, state: OverallState) -> str:
        """Determines whether debate requires additional retrieval, another round, or consolidation."""
        responses = state.get("latest_responses", [])
        additional_needed = any(r.additional_retrieval_needed for r in responses)
        add_count = state.get("additional_retrieval_count", 0)
        curr_round = state.get("current_round", 1)

        # 1. Bounded additional retrieval within round
        if additional_needed and add_count < self.config.max_additional_retrieval_per_round:
            logger.info("Agent B requested additional retrieval (count %d). Routing to additional_retrieval.", add_count + 1)
            return "additional_retrieval_node"

        # 2. Advance to next round if under round limit
        if curr_round < self.config.max_debate_rounds:
            logger.info("Advancing debate to round %d of %d.", curr_round + 1, self.config.max_debate_rounds)
            return "advance_debate_round_node"

        # 3. Otherwise conclude debate and synthesize final review
        logger.info("Debate concluded after %d rounds. Routing to orchestrator_final_review.", curr_round)
        return "orchestrator_final_review_node"

    def additional_retrieval_node(self, state: OverallState) -> Dict[str, Any]:
        """Bounded additional retrieval executed if Agent B flags missing evidence."""
        problem = state.get("original_problem_statement") or state["research_question"]
        run_id = state["run_id"]
        responses = state.get("latest_responses", [])

        # Find specific target
        target = next(
            (r.additional_retrieval_target for r in responses if r.additional_retrieval_needed and r.additional_retrieval_target),
            "Investigate disputed claim and mitigating evidence",
        )

        additional_pkg = self.retrieval_agent.retrieve(
            original_problem_statement=problem,
            report_id=run_id,
            retrieval_objective=target,
            top_k=2,
        )

        # Merge new passages into existing package
        current_pkg = state["evidence_package"]
        merged_passages = list(current_pkg.passages)
        seen_ids = {p.chunk_id for p in merged_passages}
        for new_p in additional_pkg.passages:
            if new_p.chunk_id not in seen_ids:
                merged_passages.append(new_p)
                seen_ids.add(new_p.chunk_id)

        current_pkg.passages = merged_passages
        current_pkg.search_queries.extend(additional_pkg.search_queries)

        return {
            "evidence_package": current_pkg,
            "additional_retrieval_count": state.get("additional_retrieval_count", 0) + 1,
        }

    def advance_debate_round_node(self, state: OverallState) -> Dict[str, Any]:
        """Increments round counter for the next debate iteration."""
        return {
            "current_round": state.get("current_round", 1) + 1,
            "additional_retrieval_count": 0,
        }

    # --------------------------------------------------------------------------
    # 7. Orchestrator Final Review Node
    # --------------------------------------------------------------------------

    def orchestrator_final_review_node(self, state: OverallState) -> Dict[str, Any]:
        """Step 12: Orchestrator consolidates all debate findings into FinalReviewReport."""
        problem = state.get("original_problem_statement") or state["research_question"]
        report_path = state["markdown_report_path"]
        rounds = state.get("debate_rounds", [])
        run_id = state["run_id"]

        # Synthesize debate findings container
        agreements = []
        disagreements = []
        for r in rounds:
            for resp in r.responses_from_b:
                if resp.position in ("agree", "partially_agree"):
                    agreements.append(f"Round {r.round_number}: Agreed on challenge {resp.challenge_id}")
                else:
                    disagreements.append(f"Round {r.round_number}: Disputed challenge {resp.challenge_id} - {resp.evaluation_reasoning}")

        findings = DebateFindings(
            report_id=run_id,
            rounds_completed=len(rounds),
            termination_reason="max_rounds_reached" if len(rounds) >= self.config.max_debate_rounds else "converged",
            rounds=rounds,
            summary_of_disagreements=disagreements,
            summary_of_agreements=agreements,
        )

        review_report = self.orchestrator.consolidate_final_review(
            original_problem_statement=problem,
            markdown_report_path=report_path,
            debate_findings=findings,
            run_id=run_id,
            output_dir=self.config.reports_dir,
        )

        return {
            "debate_findings": findings,
            "final_review_report": review_report,
        }

    # --------------------------------------------------------------------------
    # Graph Construction
    # --------------------------------------------------------------------------

    def build_graph(self):
        """Constructs and compiles the complete LangGraph StateGraph."""
        builder = StateGraph(OverallState)

        # 1. Add nodes
        builder.add_node("decompose_problem", self.decompose_problem_node)
        builder.add_node("refusal_handler", self.refusal_handler_node)
        builder.add_node("research_agent_node", self.research_agent_node)
        builder.add_node("validate_and_sync_research", self.validate_and_sync_research_node)
        builder.add_node("analysis_agent_a", self.analysis_agent_a_node)
        builder.add_node("analysis_agent_b", self.analysis_agent_b_node)
        builder.add_node("consolidate_final_report", self.consolidate_final_report_node)
        builder.add_node("synthesize_markdown_report_node", self.synthesize_markdown_report_node)
        builder.add_node("index_report_node", self.index_report_node)
        builder.add_node("initial_retrieval_node", self.initial_retrieval_node)
        builder.add_node("debate_agent_a_node", self.debate_agent_a_node)
        builder.add_node("debate_agent_b_node", self.debate_agent_b_node)
        builder.add_node("additional_retrieval_node", self.additional_retrieval_node)
        builder.add_node("advance_debate_round_node", self.advance_debate_round_node)
        builder.add_node("orchestrator_final_review_node", self.orchestrator_final_review_node)

        # 2. Add edges
        builder.add_edge(START, "decompose_problem")

        # Refusal check after decomposition
        builder.add_conditional_edges(
            "decompose_problem",
            self.route_tasks_to_researchers,
            ["refusal_handler", "research_agent_node"],
        )
        builder.add_edge("refusal_handler", END)

        # Research fan-in
        builder.add_edge("research_agent_node", "validate_and_sync_research")

        # Dual independent analyses
        builder.add_edge("validate_and_sync_research", "analysis_agent_a")
        builder.add_edge("validate_and_sync_research", "analysis_agent_b")

        # Report consolidation & Markdown generation
        builder.add_edge("analysis_agent_a", "consolidate_final_report")
        builder.add_edge("analysis_agent_b", "consolidate_final_report")
        builder.add_edge("consolidate_final_report", "synthesize_markdown_report_node")

        # RAG pipeline indexing & initial retrieval
        builder.add_edge("synthesize_markdown_report_node", "index_report_node")
        builder.add_edge("index_report_node", "initial_retrieval_node")

        # Debate loop
        builder.add_edge("initial_retrieval_node", "debate_agent_a_node")
        builder.add_edge("debate_agent_a_node", "debate_agent_b_node")

        # Debate conditional edge
        builder.add_conditional_edges(
            "debate_agent_b_node",
            self.check_debate_continuation,
            {
                "additional_retrieval_node": "additional_retrieval_node",
                "advance_debate_round_node": "advance_debate_round_node",
                "orchestrator_final_review_node": "orchestrator_final_review_node",
            },
        )

        # Additional retrieval routes back to Agent B evaluation
        builder.add_edge("additional_retrieval_node", "debate_agent_b_node")

        # Next round routes to Agent A
        builder.add_edge("advance_debate_round_node", "debate_agent_a_node")

        # Final review routes to END
        builder.add_edge("orchestrator_final_review_node", END)

        return builder.compile()


def run_research(
    research_question: str,
    config: Optional[AppConfig] = None,
    llm: Optional[LLMClient] = None,
    embedding_client: Optional[EmbeddingClient] = None,
    search_source: Optional[ResearchSource] = None,
    run_id: Optional[str] = None,
) -> OverallState:
    """Convenience helper to run the full research pipeline on a question."""
    app_config = config or AppConfig.from_env()
    workflow_builder = ResearchWorkflowBuilder(
        config=app_config,
        llm=llm,
        embedding_client=embedding_client,
        search_source=search_source,
    )
    graph = workflow_builder.build_graph()

    rid = run_id or f"run_{uuid.uuid4().hex[:8]}"

    initial_state: OverallState = {
        "original_problem_statement": research_question,
        "research_question": research_question,
        "run_id": rid,
        "is_refused": False,
        "refusal_reason": None,
        "clarification_request": None,
        "tasks": [],
        "research_results": [],
        "analysis_a_report": None,
        "analysis_b_report": None,
        "final_report": None,
        "markdown_report_path": None,
        "evidence_package": None,
        "current_round": 1,
        "additional_retrieval_count": 0,
        "latest_challenges": [],
        "latest_responses": [],
        "debate_rounds": [],
        "debate_findings": None,
        "final_review_report": None,
        "errors": [],
    }

    final_state = graph.invoke(initial_state)
    return final_state


_NODE_PROGRESS_MAP: Dict[str, tuple[str, int, str]] = {
    "decompose_problem": ("planning", 12, "Orchestrator decomposed research question into parallel tasks."),
    "refusal_handler": ("refused", 100, "Orchestrator refused out-of-scope or ambiguous prompt."),
    "research_agent_node": ("parallel_research", 30, "Parallel specialist agent completed web/source investigation."),
    "validate_and_sync_research": ("parallel_research", 42, "Synchronized and validated parallel specialist findings."),
    "analysis_agent_a": ("analysis", 52, "Analysis Agent A completed primary synthesis."),
    "analysis_agent_b": ("analysis", 58, "Analysis Agent B completed independent cross-analysis."),
    "consolidate_final_report": ("synthesis", 66, "Consolidated dual analyses into structured report."),
    "synthesize_markdown_report_node": ("synthesis", 72, "Generated cited Markdown research report."),
    "index_report_node": ("rag_indexing", 78, "Indexed report chunks into Qdrant + BM25 hybrid store."),
    "initial_retrieval_node": ("rag_retrieval", 82, "Retrieved initial hybrid evidence passages for debate."),
    "debate_agent_a_node": ("debate", 87, "Debate Agent A challenged claims against retrieved evidence."),
    "debate_agent_b_node": ("debate", 91, "Debate Agent B evaluated challenges and defended supported claims."),
    "additional_retrieval_node": ("debate", 93, "Retrieved additional targeted evidence for unresolved points."),
    "advance_debate_round_node": ("debate", 94, "Advancing to next adversarial debate round."),
    "orchestrator_final_review_node": ("final_review", 98, "Orchestrator completed post-debate audit and final review."),
}


def stream_research(
    research_question: str,
    config: Optional[AppConfig] = None,
    llm: Optional[LLMClient] = None,
    embedding_client: Optional[EmbeddingClient] = None,
    search_source: Optional[ResearchSource] = None,
    run_id: Optional[str] = None,
):
    """Streams LangGraph node-level progress events and yields the final OverallState."""
    app_config = config or AppConfig.from_env()
    workflow_builder = ResearchWorkflowBuilder(
        config=app_config,
        llm=llm,
        embedding_client=embedding_client,
        search_source=search_source,
    )
    graph = workflow_builder.build_graph()
    rid = run_id or f"run_{uuid.uuid4().hex[:8]}"

    accumulated_state: OverallState = {
        "original_problem_statement": research_question,
        "research_question": research_question,
        "run_id": rid,
        "is_refused": False,
        "refusal_reason": None,
        "clarification_request": None,
        "tasks": [],
        "research_results": [],
        "analysis_a_report": None,
        "analysis_b_report": None,
        "final_report": None,
        "markdown_report_path": None,
        "evidence_package": None,
        "current_round": 1,
        "additional_retrieval_count": 0,
        "latest_challenges": [],
        "latest_responses": [],
        "debate_rounds": [],
        "debate_findings": None,
        "final_review_report": None,
        "errors": [],
    }

    for update in graph.stream(dict(accumulated_state), stream_mode="updates"):
        if not isinstance(update, dict):
            continue
        for node_name, node_delta in update.items():
            if isinstance(node_delta, dict):
                for key, val in node_delta.items():
                    if key in ("research_results", "debate_rounds", "errors") and isinstance(val, list):
                        existing = accumulated_state.get(key) or []
                        accumulated_state[key] = [*existing, *val]  # type: ignore[literal-required]
                    else:
                        accumulated_state[key] = val  # type: ignore[literal-required]
            stage, pct, message = _NODE_PROGRESS_MAP.get(
                node_name, ("processing", 50, f"Completed workflow step: {node_name}")
            )
            yield (
                "progress",
                {
                    "runId": rid,
                    "node": node_name,
                    "stage": stage,
                    "progressPercent": pct,
                    "message": message,
                },
            )

    yield ("complete", accumulated_state)
