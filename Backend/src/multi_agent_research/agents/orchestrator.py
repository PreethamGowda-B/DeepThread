"""Orchestrator Agent for problem decomposition, report synthesis, and post-debate review."""

from __future__ import annotations

import json
import logging
import os
from typing import List
from multi_agent_research.llm.base import LLMClient
from multi_agent_research.models import (
    AnalysisReport,
    CriticismEvaluation,
    DebateFindings,
    FinalReport,
    FinalReviewReport,
    ResearchResult,
    ResearchTask,
    TaskDecomposition,
)

logger = logging.getLogger(__name__)



class OrchestratorAgent:
    """Coordinates high-level research workflow: task decomposition and final synthesis."""

    def __init__(self, llm: LLMClient):
        self.llm = llm

    def decompose_problem(
        self, research_question: str, max_tasks: int = 3
    ) -> TaskDecomposition:
        """Evaluates whether the problem statement can be interpreted, and decomposes it if valid."""
        cleaned = research_question.strip()
        words = cleaned.split()
        if len(words) < 2 or len(cleaned) < 8:
            logger.warning("Problem statement rejected by pre-validation: '%s'", research_question)
            return TaskDecomposition(
                is_valid_problem=False,
                refusal_reason=(
                    f"The problem statement '{research_question}' is too brief, ambiguous, or lacks context "
                    "to conduct a rigorous multi-agent research investigation."
                ),
                clarification_request=(
                    "Please provide more background information, specific objectives, or context regarding "
                    "what you wish to investigate."
                ),
                tasks=[],
                rationale="Refused by orchestrator due to insufficient information in problem statement.",
            )

        system_prompt = (
            "You are the Lead Research Orchestrator. Your role begins with critically evaluating the user's "
            "research problem statement before initiating any research.\n\n"
            "STRICT REFUSAL RULE:\n"
            "1. If you CANNOT interpret the exact problem statement because it is too vague, ambiguous, nonsensical, "
            "incoherent, or lacks sufficient background information and context (e.g. 'how does it work', 'ai stuff', "
            "'improve it', 'asdf', random words), you MUST STRICTLY REFUSE TO INITIATE RESEARCH.\n"
            "2. In case of refusal:\n"
            "   - Set is_valid_problem=false\n"
            "   - Set refusal_reason explaining why the problem statement cannot be properly interpreted\n"
            "   - Set clarification_request instructing the user: 'Please give me some more background information for that...'\n"
            "   - Leave the tasks list completely EMPTY\n"
            "   - Do NOT initiate or invent any research tasks.\n\n"
            "ACCEPTANCE RULES (When the problem statement is clear, concrete, and interpretable):\n"
            "1. Set is_valid_problem=true\n"
            f"2. Decompose the problem into 2 to {max_tasks} distinct, focused research tasks.\n"
            "3. Ensure tasks cover different angles (prior work, technical methods & evidence, limitations/challenges).\n"
            "4. Provide targeted search queries for each task."
        )

        user_prompt = (
            f"User Research Problem Statement: \"{research_question}\"\n\n"
            "Evaluate whether this problem statement can be interpreted with sufficient clarity. "
            "If not, strictly refuse it. If valid, decompose it into focused research tasks."
        )

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        logger.info("Evaluating and decomposing research problem: '%s'", research_question)
        decomposition = self.llm.generate_structured(messages, TaskDecomposition)

        if not decomposition.is_valid_problem or not decomposition.tasks:
            decomposition.is_valid_problem = False
            decomposition.tasks = []
            if not decomposition.clarification_request:
                decomposition.clarification_request = (
                    "Please give me some more background information and context for that so I can properly investigate it."
                )

        return decomposition

    def consolidate_report(
        self,
        research_question: str,
        tasks: List[ResearchTask],
        research_results: List[ResearchResult],
        analysis_a: AnalysisReport,
        analysis_b: AnalysisReport,
    ) -> FinalReport:
        """Synthesizes research findings and independent analyses into a final comprehensive report."""
        system_prompt = (
            "You are the Chief Research Synthesizer. Your job is to consolidate the findings of "
            "parallel research agents and two independent analysis agents into a rigorous final report.\n\n"
            "CRITICAL RULES:\n"
            "1. Do NOT force artificial consensus. If Analysis Agent A and Analysis Agent B reach different "
            "interpretations or highlight different priorities, preserve and highlight those differences.\n"
            "2. Distinguish clearly between evidence-backed findings and speculative assumptions or uncertainties.\n"
            "3. Consolidate all external sources referenced across the research.\n"
            "4. Highlight critical limitations, deployment hurdles, and unresolved questions."
        )

        # Build research summary text
        research_summary_parts = []
        all_sources = []
        for res in research_results:
            research_summary_parts.append(
                f"### Task {res.task_id}: {res.assigned_task} (Status: {res.status})\n"
                f"- Findings: {'; '.join(res.key_findings)}\n"
                f"- Limitations: {'; '.join(res.limitations_and_uncertainties)}\n"
            )
            all_sources.extend(res.sources)

        # Deduplicate sources by URL
        seen_urls = set()
        deduped_sources = []
        for src in all_sources:
            if src.url not in seen_urls:
                seen_urls.add(src.url)
                deduped_sources.append(src)

        research_summary_str = "\n".join(research_summary_parts)

        user_prompt = (
            f"Original Research Question: \"{research_question}\"\n\n"
            f"--- COLLECTED RESEARCH EVIDENCE ---\n"
            f"{research_summary_str}\n\n"
            f"--- INDEPENDENT ANALYSIS AGENT A ({analysis_a.analytical_perspective}) ---\n"
            f"Summary: {analysis_a.analysis_summary}\n"
            f"Main Findings: {analysis_a.main_findings}\n"
            f"Relationships: {analysis_a.relationships_between_findings}\n"
            f"Evidence Evaluations: {analysis_a.evidence_evaluations}\n"
            f"Limitations: {analysis_a.limitations_and_uncertainties}\n\n"
            f"--- INDEPENDENT ANALYSIS AGENT B ({analysis_b.analytical_perspective}) ---\n"
            f"Summary: {analysis_b.analysis_summary}\n"
            f"Main Findings: {analysis_b.main_findings}\n"
            f"Relationships: {analysis_b.relationships_between_findings}\n"
            f"Evidence Evaluations: {analysis_b.evidence_evaluations}\n"
            f"Limitations: {analysis_b.limitations_and_uncertainties}\n\n"
            f"Synthesize the consolidated Final Report adhering strictly to the FinalReport schema."
        )

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        logger.info("Consolidating final report from %s research tasks and 2 analyses.", len(research_results))
        final_report = self.llm.generate_structured(messages, FinalReport)
        
        # Ensure sources and metadata are complete
        if not final_report.supporting_sources and deduped_sources:
            final_report.supporting_sources = deduped_sources
            
        final_report.metadata.update({
            "task_count": len(tasks),
            "completed_tasks": sum(1 for r in research_results if r.status == "completed"),
            "source_count": len(final_report.supporting_sources),
        })

        return final_report

    def synthesize_markdown_report(
        self,
        final_report: FinalReport,
        run_id: str,
        output_dir: str = "./reports",
    ) -> str:
        """Converts the consolidated FinalReport into a structured Markdown document and saves it."""
        os.makedirs(output_dir, exist_ok=True)
        report_path = os.path.join(output_dir, f"report_{run_id}.md")

        # Format sources
        sources_md = []
        for idx, src in enumerate(final_report.supporting_sources, start=1):
            date_str = f" ({src.publication_date})" if src.publication_date else ""
            snippet_str = f"\n  > {src.snippet}" if src.snippet else ""
            sources_md.append(f"{idx}. **[{src.title}]({src.url})**{date_str}{snippet_str}")
        sources_text = "\n".join(sources_md) if sources_md else "_No external sources recorded._"

        # Format sections
        lines = [
            f"# Research Report: {final_report.research_question}",
            "",
            f"**Run Identifier**: `{run_id}`",
            "",
            "## 1. Executive Summary & Scope",
            final_report.summary_of_findings,
            "",
            f"**Investigation Scope**: {final_report.scope}",
            "",
            "## 2. Analysis Agent 1 Findings: Methodological & Technical Rigor",
            "\n".join(f"- {f}" for f in final_report.analysis_a_findings) or "_No findings specified._",
            "",
            "## 3. Analysis Agent 2 Findings: Practical Realities & Operational Feasibility",
            "\n".join(f"- {f}" for f in final_report.analysis_b_findings) or "_No findings specified._",
            "",
            "## 4. Areas of Consensus and Agreement",
            "\n".join(f"- {a}" for a in final_report.areas_of_agreement) or "_No unanimous agreements noted._",
            "",
            "## 5. Differences in Interpretation and Alternative Views",
            "\n".join(f"- {d}" for d in final_report.differences_in_interpretation) or "_No divergent interpretations._",
            "",
            "## 6. Limitations, Uncertainties, and Unresolved Questions",
            "\n".join(f"- {l}" for l in final_report.limitations_and_unresolved_questions) or "_None identified._",
            "",
            "## 7. Sourced References and Evidence Base",
            sources_text,
            "",
        ]

        markdown_content = "\n".join(lines)
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(markdown_content)

        logger.info("Markdown report successfully saved to %s", report_path)
        return report_path

    def consolidate_final_review(
        self,
        original_problem_statement: str,
        markdown_report_path: str,
        debate_findings: DebateFindings,
        run_id: str,
        output_dir: str = "./reports",
    ) -> FinalReviewReport:
        """Consolidates debate findings into a comprehensive structured final review, saved separately."""
        os.makedirs(output_dir, exist_ok=True)
        review_md_path = os.path.join(output_dir, f"review_{run_id}.md")
        review_json_path = os.path.join(output_dir, f"review_{run_id}.json")

        # Read original markdown report if accessible
        report_text = ""
        if os.path.isfile(markdown_report_path):
            with open(markdown_report_path, "r", encoding="utf-8") as f:
                report_text = f.read()

        # Build debate trace for LLM synthesis
        debate_trace_parts = []
        for r in debate_findings.rounds:
            debate_trace_parts.append(f"### Debate Round {r.round_number}")
            for c in r.challenges_from_a:
                debate_trace_parts.append(
                    f"- **Agent A Challenge ({c.criticism_type})**: {c.target_claim}\n"
                    f"  Critique: {c.critique_explanation}\n"
                    f"  Significance: {c.significance_to_original_problem}\n"
                    f"  Passages: {c.supporting_passage_ids}\n"
                )
            for resp in r.responses_from_b:
                debate_trace_parts.append(
                    f"- **Agent B Response ({resp.position})** to Challenge {resp.challenge_id}:\n"
                    f"  Reasoning: {resp.evaluation_reasoning}\n"
                    f"  Flaws in Agent A: {resp.weaknesses_in_agent_a_reasoning}\n"
                    f"  Passages: {resp.supporting_passage_ids}\n"
                )
        debate_trace_str = "\n".join(debate_trace_parts)

        system_prompt = (
            "You are the Orchestrator synthesizing the Post-Debate Final Review Report.\n\n"
            "YOUR OBJECTIVE:\n"
            "Synthesize an authoritative, balanced final review assessing the validity of the research report "
            "in light of the debate rounds conducted between Debate Agent A (Critical Examiner) and "
            "Debate Agent B (Independent Challenger).\n\n"
            "MANDATORY OUTPUT SECTIONS:\n"
            "1. supported_criticisms: Criticisms conclusively substantiated by evidence and agreed by both agents.\n"
            "2. partially_supported_criticisms: Criticisms that highlight plausible concerns but lack definitive proof.\n"
            "3. rejected_or_weakened_criticisms: Criticisms from Agent A that were refuted or exposed as flawed by Agent B.\n"
            "4. unresolved_disagreements: Legitimate controversies where agents maintain conflicting valid viewpoints.\n"
            "5. missing_information_and_gaps: Gaps in the original research report exposed during debate.\n"
            "6. recommended_report_improvements: Concrete steps to amend the report.\n"
            "7. final_assessment: Definitive evaluation of report reliability regarding the original problem.\n\n"
            "CRITICAL RULES:\n"
            "- Ground every assessment in the original research problem statement.\n"
            "- Do not erase disagreements. Unresolved disputes must be highlighted.\n"
            "- Return strictly valid JSON adhering to the FinalReviewReport schema."
        )

        user_prompt = (
            f"Original Research Problem Statement:\n\"{original_problem_statement}\"\n\n"
            f"Markdown Report Path: {markdown_report_path}\n\n"
            f"--- DEBATE TRACE ACROSS {debate_findings.rounds_completed} ROUNDS ---\n"
            f"{debate_trace_str}\n\n"
            f"--- ORIGINAL REPORT EXCERPT ---\n"
            f"{report_text[:2500]}\n\n"
            f"Synthesize the FinalReviewReport."
        )

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        logger.info("Orchestrator synthesizing FinalReviewReport for run '%s'", run_id)
        review = self.llm.generate_structured(messages, FinalReviewReport)

        # Set verified invariants
        review.research_run_id = run_id
        review.original_problem_statement = original_problem_statement
        review.markdown_report_path = markdown_report_path
        review.metadata.update({
            "rounds_analyzed": debate_findings.rounds_completed,
            "termination_reason": debate_findings.termination_reason,
            "review_markdown_path": review_md_path,
        })

        # Save JSON review
        with open(review_json_path, "w", encoding="utf-8") as f:
            f.write(review.model_dump_json(indent=2))

        # Format and save Markdown review
        md_lines = [
            "# Post-Debate Final Review Report",
            "",
            f"**Research Run ID**: `{run_id}`  ",
            f"**Original Problem Statement**: \"{original_problem_statement}\"  ",
            f"**Associated Markdown Report**: `{markdown_report_path}`  ",
            "",
            "## Executive Summary",
            review.review_summary,
            "",
            "## Section A: Supported Criticisms",
            *([
                f"- **{c.criticism}**\n  - *Reasoning*: {c.reasoning}\n  - *Passages*: {', '.join(c.relevant_passages) or 'None'}\n  - *Significance*: {c.significance_to_problem}"
                for c in review.supported_criticisms
            ] if review.supported_criticisms else ["_No criticisms fully supported._"]),
            "",
            "## Section B: Partially Supported Criticisms",
            *([
                f"- **{c.criticism}**\n  - *Reasoning*: {c.reasoning}\n  - *Passages*: {', '.join(c.relevant_passages) or 'None'}\n  - *Significance*: {c.significance_to_problem}"
                for c in review.partially_supported_criticisms
            ] if review.partially_supported_criticisms else ["_No partially supported criticisms._"]),
            "",
            "## Section C: Rejected or Weakened Criticisms",
            *([
                f"- **{c.criticism}**\n  - *Reasoning*: {c.reasoning}\n  - *Refutation Passages*: {', '.join(c.relevant_passages) or 'None'}\n  - *Significance*: {c.significance_to_problem}"
                for c in review.rejected_or_weakened_criticisms
            ] if review.rejected_or_weakened_criticisms else ["_No criticisms rejected._"]),
            "",
            "## Section D: Unresolved Disagreements",
            *([
                f"- **{c.criticism}**\n  - *Tension*: {c.reasoning}\n  - *Relevance*: {c.significance_to_problem}"
                for c in review.unresolved_disagreements
            ] if review.unresolved_disagreements else ["_No persistent disagreements._"]),
            "",
            "## Section E: Missing Information and Research Gaps",
            *([f"- {g}" for g in review.missing_information_and_gaps] if review.missing_information_and_gaps else ["_None recorded._"]),
            "",
            "## Section F: Recommended Report Improvements",
            *([f"- {i}" for i in review.recommended_report_improvements] if review.recommended_report_improvements else ["_No improvements recommended._"]),
            "",
            "## Section G: Final Orchestrator Assessment",
            review.final_assessment,
            "",
            "## Section H: Review Trace & Metadata",
            f"- **Rounds Analyzed**: {debate_findings.rounds_completed}",
            f"- **Debate Termination Reason**: `{debate_findings.termination_reason}`",
            f"- **Report Status**: Original report preserved unchanged at `{markdown_report_path}`.",
            "",
        ]

        with open(review_md_path, "w", encoding="utf-8") as f:
            f.write("\n".join(md_lines))

        logger.info("Final review saved to %s and %s", review_md_path, review_json_path)
        return review

