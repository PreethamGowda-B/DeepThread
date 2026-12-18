"""Multi-agent roles package."""

from multi_agent_research.agents.analyst import (
    AnalysisAgent,
    create_analysis_agent_a,
    create_analysis_agent_b,
)
from multi_agent_research.agents.debate_agents import DebateAgentA, DebateAgentB
from multi_agent_research.agents.orchestrator import OrchestratorAgent
from multi_agent_research.agents.researcher import ResearcherAgent
from multi_agent_research.agents.retrieval_agent import RetrievalAgent

__all__ = [
    "OrchestratorAgent",
    "ResearcherAgent",
    "AnalysisAgent",
    "create_analysis_agent_a",
    "create_analysis_agent_b",
    "RetrievalAgent",
    "DebateAgentA",
    "DebateAgentB",
]
