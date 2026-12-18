"""Independent Analysis Agents for analytical evaluation of research findings."""

from __future__ import annotations

import logging
from typing import List
from multi_agent_research.llm.base import LLMClient
from multi_agent_research.models import AnalysisReport, ResearchResult

logger = logging.getLogger(__name__)


class AnalysisAgent:
    """Performs an independent analytical evaluation of collected research findings."""

    def __init__(
        self,
        analyst_id: str,
        perspective_name: str,
        perspective_focus: str,
        llm: LLMClient,
    ):
        self.analyst_id = analyst_id
        self.perspective_name = perspective_name
        self.perspective_focus = perspective_focus
        self.llm = llm

    def analyze(
        self, research_question: str, research_results: List[ResearchResult]
    ) -> AnalysisReport:
        """Independently evaluates the collected research evidence under its designated perspective."""
        logger.info("[%s] Conducting independent analysis under lens: %s", self.analyst_id, self.perspective_name)

        # Assemble collected research findings into neutral presentation
        evidence_blocks = []
        nl = "\n"
        for res in research_results:
            if res.status == "completed":
                findings_str = nl.join(f"  * {f}" for f in res.key_findings)
                evidence_items = []
                for e in res.supporting_evidence:
                    source_label = e.source_url if e.source_url else "assumption"
                    evidence_items.append(f"  * {e.claim} [source: {source_label}]")
                evidence_str_part = nl.join(evidence_items)
                limits_str = nl.join(f"  * {l}" for l in res.limitations_and_uncertainties)

                block = (
                    f"### Task {res.task_id}: {res.assigned_task}\n"
                    f"- Key Findings:\n{findings_str}\n"
                    f"- Evidence:\n{evidence_str_part}\n"
                    f"- Limitations Noted:\n{limits_str}"
                )
                evidence_blocks.append(block)
            else:
                evidence_blocks.append(
                    f"### Task {res.task_id}: Failed during execution ({res.error_message})"
                )

        evidence_str = "\n\n".join(evidence_blocks)

        system_prompt = (
            f"You are {self.analyst_id}, an expert independent scientific analyst.\n"
            f"Your analytical focus is: {self.perspective_name} ({self.perspective_focus}).\n\n"
            f"GUIDELINES:\n"
            f"1. Conduct your own fresh, completely independent examination of the research evidence.\n"
            f"2. You do not have access to any other analyst's work or intermediate thoughts.\n"
            f"3. Evaluate the quality and relevance of the evidence objectively from your perspective.\n"
            f"4. Identify relationships between findings, key limitations, and critical unresolved questions.\n"
            f"5. Do not invent facts beyond the evidence; critique the strengths and gaps in what was gathered."
        )

        user_prompt = (
            f"Original Research Question: \"{research_question}\"\n\n"
            f"Collected Research Evidence:\n"
            f"{evidence_str}\n\n"
            f"Please produce your structured analysis report adhering strictly to the AnalysisReport schema."
        )

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        try:
            report = self.llm.generate_structured(messages, AnalysisReport)
            report.analyst_id = self.analyst_id
            report.analytical_perspective = self.perspective_name
            return report
        except Exception as e:
            logger.error("[%s] Analysis generation failed: %s", self.analyst_id, e)
            return AnalysisReport(
                analyst_id=self.analyst_id,
                analytical_perspective=self.perspective_name,
                analysis_summary=f"Analysis could not be completed due to error: {e}",
                main_findings=[],
                relationships_between_findings=[],
                evidence_evaluations=[f"Error evaluating evidence: {e}"],
                limitations_and_uncertainties=["Agent encountered model generation failure."],
                unresolved_questions=["Was the source evidence sufficient for evaluation?"],
            )


def create_analysis_agent_a(llm: LLMClient) -> AnalysisAgent:
    """Creates Analysis Agent A: Focuses on Technical & Methodological Rigor."""
    return AnalysisAgent(
        analyst_id="Analysis Agent A",
        perspective_name="Technical & Methodological Rigor",
        perspective_focus=(
            "Examines the technical mechanics, experimental benchmark validity, algorithmic soundness, "
            "and direct empirical relationships between findings."
        ),
        llm=llm,
    )


def create_analysis_agent_b(llm: LLMClient) -> AnalysisAgent:
    """Creates Analysis Agent B: Focuses on Operational Feasibility & Critical Limitations."""
    return AnalysisAgent(
        analyst_id="Analysis Agent B",
        perspective_name="Operational Feasibility & Critical Limitations",
        perspective_focus=(
            "Examines practical implementation barriers, edge resource constraints, real-world farm conditions, "
            "potential failure modes, and alternative interpretations."
        ),
        llm=llm,
    )
