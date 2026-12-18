"""Tests for Orchestrator, Researcher, and Analysis agents."""

from multi_agent_research.agents.analyst import (
    create_analysis_agent_a,
    create_analysis_agent_b,
)
from multi_agent_research.agents.orchestrator import OrchestratorAgent
from multi_agent_research.agents.researcher import ResearcherAgent
from multi_agent_research.llm.mock_client import MockLLMClient
from multi_agent_research.models import ResearchTask
from multi_agent_research.search.mock import MockSearchSource


def test_orchestrator_decompose_problem():
    llm = MockLLMClient()
    orchestrator = OrchestratorAgent(llm)

    decomposition = orchestrator.decompose_problem(
        "How can artificial intelligence improve crop disease detection?",
        max_tasks=3,
    )

    assert decomposition.is_valid_problem is True
    assert len(decomposition.tasks) == 3
    for t in decomposition.tasks:
        assert isinstance(t, ResearchTask)
        assert t.task_id.startswith("task_")
        assert len(t.suggested_queries) > 0


def test_orchestrator_refuses_vague_problem():
    llm = MockLLMClient()
    orchestrator = OrchestratorAgent(llm)

    # 1. Extremely brief / gibberish statement (caught by pre-check)
    res_short = orchestrator.decompose_problem("asdf")
    assert res_short.is_valid_problem is False
    assert len(res_short.tasks) == 0
    assert "brief" in res_short.refusal_reason or "vague" in res_short.refusal_reason
    assert "background information" in res_short.clarification_request

    # 2. Vague multi-word statement
    res_vague = orchestrator.decompose_problem("how does stuff work in random things")
    assert res_vague.is_valid_problem is False
    assert len(res_vague.tasks) == 0
    assert "background information" in res_vague.clarification_request


def test_researcher_agent_execution():
    llm = MockLLMClient()
    search = MockSearchSource()
    researcher = ResearcherAgent("research_agent_1", llm, search)

    task = ResearchTask(
        task_id="task_1",
        title="Plant Pathology CNNs",
        description="Investigate CNN architectures for leaf diagnosis.",
        focus_area="computer_vision",
        suggested_queries=["crop disease detection convolutional neural networks"],
    )

    result = researcher.execute_task(task, "Crop disease detection", max_search_results=3)

    assert result.status == "completed"
    assert result.task_id == "task_1"
    assert len(result.key_findings) > 0
    assert len(result.sources) > 0
    assert result.sources[0].url.startswith("http")


def test_researcher_agent_handles_error():
    class BrokenSearch(MockSearchSource):
        def search(self, query: str, max_results: int = 5):
            raise RuntimeError("Network disconnected")

    class FailingLLM(MockLLMClient):
        def generate_structured(self, messages, schema, temperature=0.2):
            raise RuntimeError("Inference failed")

    researcher = ResearcherAgent("research_agent_fail", FailingLLM(), BrokenSearch())
    task = ResearchTask(
        task_id="task_fail",
        title="Broken Task",
        description="Will fail.",
        focus_area="none",
        suggested_queries=["query"],
    )

    result = researcher.execute_task(task, "Question")
    assert result.status == "failed"
    assert "Inference failed" in result.error_message


def test_analysis_agents_have_distinct_perspectives():
    llm = MockLLMClient()
    search = MockSearchSource()
    researcher = ResearcherAgent("researcher_1", llm, search)

    task = ResearchTask(
        task_id="task_1",
        title="Computer Vision in Agriculture",
        description="Deep learning benchmarks",
        focus_area="methods",
        suggested_queries=["crop disease detection"],
    )
    result = researcher.execute_task(task, "Question")

    analyst_a = create_analysis_agent_a(llm)
    analyst_b = create_analysis_agent_b(llm)

    report_a = analyst_a.analyze("Question", [result])
    report_b = analyst_b.analyze("Question", [result])

    assert report_a.analyst_id == "Analysis Agent A"
    assert report_b.analyst_id == "Analysis Agent B"
    assert report_a.analytical_perspective != report_b.analytical_perspective
    assert report_a.analysis_summary != report_b.analysis_summary
