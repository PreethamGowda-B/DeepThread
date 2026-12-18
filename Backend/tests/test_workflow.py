"""Tests for end-to-end LangGraph workflow execution."""

from multi_agent_research.config import AppConfig
from multi_agent_research.graph.workflow import ResearchWorkflowBuilder, run_research
from multi_agent_research.llm.mock_client import MockLLMClient
from multi_agent_research.models import FinalReport
from multi_agent_research.search.mock import MockSearchSource


def test_end_to_end_research_workflow():
    config = AppConfig(
        groq_api_key="mock-key",
        groq_base_url="https://api.groq.com/openai/v1",
        groq_model="llama-3.3-70b-versatile",
        groq_timeout=30.0,
        groq_max_retries=1,
        search_provider="mock",
        tavily_api_key=None,
        max_research_tasks=3,
        max_search_results_per_task=4,
        use_mock_llm=True,
    )

    llm = MockLLMClient()
    search = MockSearchSource()

    question = "How can artificial intelligence improve crop disease detection?"
    final_state = run_research(question, config=config, llm=llm, search_source=search)

    # 1. Check tasks decomposed
    tasks = final_state["tasks"]
    assert len(tasks) == 3

    # 2. Check parallel research results aggregated
    results = final_state["research_results"]
    assert len(results) == 3
    for r in results:
        assert r.status == "completed"
        assert len(r.key_findings) > 0

    # 3. Check independent analyses preserved separately
    report_a = final_state["analysis_a_report"]
    report_b = final_state["analysis_b_report"]
    assert report_a is not None
    assert report_b is not None
    assert report_a.analyst_id == "Analysis Agent A"
    assert report_b.analyst_id == "Analysis Agent B"
    assert report_a != report_b

    # 4. Check consolidated final report
    final_report = final_state["final_report"]
    assert isinstance(final_report, FinalReport)
    assert final_report.research_question == question
    assert final_report.scope
    assert final_report.summary_of_findings
    assert len(final_report.areas_of_agreement) > 0
    assert len(final_report.differences_in_interpretation) > 0
    assert len(final_report.supporting_sources) > 0
    assert len(final_report.limitations_and_unresolved_questions) > 0

    # 5. Check original problem statement preserved across state
    assert final_state["original_problem_statement"] == question

    # 6. Check Markdown report synthesized and saved
    md_path = final_state["markdown_report_path"]
    assert md_path is not None
    import os
    assert os.path.isfile(md_path)

    # 7. Check hybrid RAG evidence package retrieved
    ev_pkg = final_state["evidence_package"]
    assert ev_pkg is not None
    assert ev_pkg.original_problem_statement == question
    assert len(ev_pkg.passages) > 0

    # 8. Check debate rounds completed
    debate_rounds = final_state["debate_rounds"]
    assert len(debate_rounds) > 0
    assert final_state["debate_findings"] is not None

    # 9. Check Orchestrator Final Review Report synthesized
    review = final_state["final_review_report"]
    assert review is not None
    assert review.original_problem_statement == question
    assert review.research_run_id == final_state["run_id"]
    assert len(review.supported_criticisms) > 0
    assert review.final_assessment



def test_workflow_refuses_vague_question_without_initiating_research():
    config = AppConfig(
        groq_api_key="mock-key",
        groq_base_url="https://api.groq.com/openai/v1",
        groq_model="llama-3.3-70b-versatile",
        groq_timeout=30.0,
        groq_max_retries=1,
        search_provider="mock",
        tavily_api_key=None,
        max_research_tasks=3,
        max_search_results_per_task=4,
        use_mock_llm=True,
    )

    llm = MockLLMClient()
    search = MockSearchSource()

    # Vague question
    vague_question = "do random stuff and things"
    final_state = run_research(vague_question, config=config, llm=llm, search_source=search)

    # 1. State must indicate refusal
    assert final_state["is_refused"] is True
    assert final_state["refusal_reason"] is not None
    assert "background information" in final_state["clarification_request"].lower()

    # 2. No research tasks should exist or have executed
    assert len(final_state["tasks"]) == 0
    assert len(final_state["research_results"]) == 0
    assert final_state["analysis_a_report"] is None
    assert final_state["analysis_b_report"] is None
    assert final_state["final_report"] is None


def test_workflow_builder_graph_compiles():
    config = AppConfig(
        groq_api_key="mock-key",
        groq_base_url="https://api.groq.com/openai/v1",
        groq_model="llama-3.3-70b-versatile",
        groq_timeout=30.0,
        groq_max_retries=1,
        search_provider="mock",
        tavily_api_key=None,
        max_research_tasks=2,
        max_search_results_per_task=2,
        use_mock_llm=True,
    )
    builder = ResearchWorkflowBuilder(config=config, llm=MockLLMClient(), search_source=MockSearchSource())
    compiled_graph = builder.build_graph()
    assert compiled_graph is not None
