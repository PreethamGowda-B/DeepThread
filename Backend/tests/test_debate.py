"""Tests for debate agents, problem-aware retrieval, and orchestrator review consolidation."""

import os
import pytest
from multi_agent_research.agents.debate_agents import DebateAgentA, DebateAgentB
from multi_agent_research.agents.orchestrator import OrchestratorAgent
from multi_agent_research.agents.retrieval_agent import RetrievalAgent
from multi_agent_research.config import AppConfig
from multi_agent_research.llm.mock_client import MockEmbeddingClient, MockLLMClient
from multi_agent_research.models import (
    DebateChallenge,
    DebateFindings,
    DebateResponse,
    DebateRound,
    EvidencePassage,
    FinalReport,
    FinalReviewReport,
    RetrievedEvidencePackage,
)
from multi_agent_research.rag.pipeline import ReportRAGPipeline


@pytest.fixture
def test_setup():
    config = AppConfig(qdrant_location=":memory:", use_mock_llm=True)
    llm = MockLLMClient()
    embedder = MockEmbeddingClient()
    pipeline = ReportRAGPipeline(config, embedder)

    markdown_text = (
        "# Agricultural AI Report\n\n"
        "## 1. Laboratory Benchmarks\n"
        "Evaluation across laboratory leaf datasets yields high diagnostic fidelity.\n\n"
        "## 2. Field Deployment\n"
        "Multispectral sensors mounted on drones mitigate shadow occlusions in farm trials.\n"
    )
    pipeline.index_report(markdown_text, report_id="test_run_123")

    return {
        "config": config,
        "llm": llm,
        "pipeline": pipeline,
        "report_id": "test_run_123",
        "markdown_text": markdown_text,
    }


def test_retrieval_agent_problem_aware(test_setup):
    """Verifies that RetrievalAgent constructs queries incorporating original_problem_statement."""
    pipeline = test_setup["pipeline"]
    retrieval_agent = RetrievalAgent(pipeline)

    original_problem = "How can artificial intelligence improve crop disease detection?"
    pkg = retrieval_agent.retrieve(
        original_problem_statement=original_problem,
        report_id=test_setup["report_id"],
        retrieval_objective="Examine laboratory benchmark accuracy",
        top_k=2,
    )

    assert isinstance(pkg, RetrievedEvidencePackage)
    assert pkg.original_problem_statement == original_problem
    assert pkg.report_id == test_setup["report_id"]
    assert len(pkg.passages) > 0
    assert pkg.is_sufficient is True


def test_debate_agent_a_generates_grounded_challenges(test_setup):
    """Verifies DebateAgentA generates structured challenges with cited passage IDs."""
    llm = test_setup["llm"]
    agent_a = DebateAgentA(llm)

    passage = EvidencePassage(
        chunk_id="chunk_1",
        report_id=test_setup["report_id"],
        section_heading="1. Laboratory Benchmarks",
        content="Evaluation across laboratory leaf datasets yields high diagnostic fidelity.",
        expanded_content="### [Parent Section]: 1. Laboratory Benchmarks\nEvaluation across laboratory leaf datasets yields high diagnostic fidelity.",
        source_location="Section '1. Laboratory Benchmarks', Lines 3-4",
    )
    pkg = RetrievedEvidencePackage(
        original_problem_statement="How can artificial intelligence improve crop disease detection?",
        report_id=test_setup["report_id"],
        retrieval_objective="Review accuracy claims",
        search_queries=["accuracy claims"],
        passages=[passage],
    )

    challenges = agent_a.generate_challenges(
        original_problem_statement="How can artificial intelligence improve crop disease detection?",
        report_markdown=test_setup["markdown_text"],
        evidence_package=pkg,
    )

    assert len(challenges) > 0
    ch = challenges[0]
    assert isinstance(ch, DebateChallenge)
    assert ch.target_claim
    assert ch.criticism_type
    assert ch.significance_to_original_problem
    assert len(ch.supporting_passage_ids) > 0


def test_debate_agent_b_evaluates_critique_independently(test_setup):
    """Verifies DebateAgentB evaluates criticisms, preserving nuance and disagreement."""
    llm = test_setup["llm"]
    agent_b = DebateAgentB(llm)

    challenge = DebateChallenge(
        challenge_id="challenge_1",
        target_claim="High classification performance reported across controlled benchmarks translates to production efficacy.",
        criticism_type="unstated_assumption",
        critique_explanation="Conflates laboratory benchmark metrics with real-world in-field disease diagnosis.",
        significance_to_original_problem="Directly impacts whether AI can reliably improve crop disease detection.",
        supporting_passage_ids=["chunk_1"],
    )

    passage = EvidencePassage(
        chunk_id="chunk_2",
        report_id=test_setup["report_id"],
        section_heading="2. Field Deployment",
        content="Multispectral sensors mounted on drones mitigate shadow occlusions in farm trials.",
        expanded_content="### [Parent Section]: 2. Field Deployment\nMultispectral sensors mounted on drones mitigate shadow occlusions in farm trials.",
        source_location="Section '2. Field Deployment', Lines 7-8",
    )
    pkg = RetrievedEvidencePackage(
        original_problem_statement="How can artificial intelligence improve crop disease detection?",
        report_id=test_setup["report_id"],
        retrieval_objective="Review accuracy claims",
        passages=[passage],
    )

    responses = agent_b.evaluate_challenges(
        original_problem_statement="How can artificial intelligence improve crop disease detection?",
        report_markdown=test_setup["markdown_text"],
        evidence_package=pkg,
        challenges=[challenge],
        round_number=1,
    )

    assert len(responses) == 1
    resp = responses[0]
    assert isinstance(resp, DebateResponse)
    assert resp.challenge_id == "challenge_1"
    assert resp.position in ["agree", "disagree", "partially_agree", "additional_criticism"]
    assert resp.evaluation_reasoning


def test_orchestrator_final_review_generation_and_file_separation(tmp_path, test_setup):
    """Verifies Orchestrator generates Sections A-H and writes review separately from report."""
    llm = test_setup["llm"]
    orchestrator = OrchestratorAgent(llm)

    # 1. Synthesize and save original markdown report
    final_report = llm.generate_structured([], FinalReport)
    report_path = orchestrator.synthesize_markdown_report(
        final_report=final_report,
        run_id="run_sep_test",
        output_dir=str(tmp_path),
    )
    assert os.path.isfile(report_path)
    with open(report_path, "r") as f:
        original_report_content = f.read()

    # 2. Simulate debate findings
    findings = DebateFindings(
        report_id="run_sep_test",
        rounds_completed=2,
        termination_reason="max_rounds_reached",
        rounds=[],
        summary_of_disagreements=["Disagreement on offline MobileNet feasibility"],
        summary_of_agreements=["Agreement on laboratory lighting bias"],
    )

    problem = "How can artificial intelligence improve crop disease detection?"
    review = orchestrator.consolidate_final_review(
        original_problem_statement=problem,
        markdown_report_path=report_path,
        debate_findings=findings,
        run_id="run_sep_test",
        output_dir=str(tmp_path),
    )

    assert isinstance(review, FinalReviewReport)
    assert review.original_problem_statement == problem
    assert review.research_run_id == "run_sep_test"

    # Verify Sections A-H exist
    assert hasattr(review, "supported_criticisms")
    assert hasattr(review, "partially_supported_criticisms")
    assert hasattr(review, "rejected_or_weakened_criticisms")
    assert hasattr(review, "unresolved_disagreements")
    assert hasattr(review, "missing_information_and_gaps")
    assert hasattr(review, "recommended_report_improvements")
    assert hasattr(review, "final_assessment")
    assert hasattr(review, "metadata")

    review_md_path = os.path.join(str(tmp_path), "review_run_sep_test.md")
    review_json_path = os.path.join(str(tmp_path), "review_run_sep_test.json")
    assert os.path.isfile(review_md_path)
    assert os.path.isfile(review_json_path)

    # Ensure original markdown report was NOT modified or overwritten
    with open(report_path, "r") as f:
        assert f.read() == original_report_content
