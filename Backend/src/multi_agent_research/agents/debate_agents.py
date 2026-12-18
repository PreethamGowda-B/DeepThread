"""Debate Agents for retrieval-grounded report challenge and independent critical evaluation."""

from __future__ import annotations

import logging
from typing import List, Optional
from multi_agent_research.llm.base import LLMClient
from multi_agent_research.models import (
    DebateChallenge,
    DebateResponse,
    DebateRound,
    EvidencePassage,
    RetrievedEvidencePackage,
)

logger = logging.getLogger(__name__)


def _format_passages_context(passages: List[EvidencePassage]) -> str:
    """Formats retrieved passages into a structured text context for agents."""
    if not passages:
        return "No specific passages retrieved."
    lines = []
    for p in passages:
        lines.append(
            f"--- PASSAGE ID: {p.chunk_id} ({p.source_location}) ---\n"
            f"[Parent Section]: {p.section_heading}\n"
            f"[Content]:\n{p.content}\n"
            f"[Expanded Surrounding Context]:\n{p.expanded_content}\n"
        )
    return "\n".join(lines)


class DebateAgentA:
    """Debate Agent A: Critical Examiner.
    
    Examines the Markdown report and retrieved evidence to identify weaknesses,
    unsupported claims, contradictions, logical gaps, unstated assumptions, and overgeneralizations.
    """

    def __init__(self, llm: LLMClient):
        self.llm = llm

    def generate_challenges(
        self,
        original_problem_statement: str,
        report_markdown: str,
        evidence_package: RetrievedEvidencePackage,
        previous_rounds: Optional[List[DebateRound]] = None,
        max_challenges: int = 2,
    ) -> List[DebateChallenge]:
        """Critically evaluates the report and formulates structured debate challenges."""
        logger.info(
            "DebateAgentA examining report with %d retrieved passages for problem: '%s'",
            len(evidence_package.passages),
            original_problem_statement[:50],
        )

        passages_text = _format_passages_context(evidence_package.passages)

        previous_context = ""
        if previous_rounds:
            previous_context = "\n--- PREVIOUS ROUNDS TRACE ---\n"
            for r in previous_rounds:
                previous_context += f"Round {r.round_number}:\n"
                for c in r.challenges_from_a:
                    previous_context += f"- Challenge {c.challenge_id} ({c.criticism_type}): {c.target_claim}\n"
                for resp in r.responses_from_b:
                    previous_context += f"  - Agent B Evaluation ({resp.position}): {resp.evaluation_reasoning}\n"

        system_prompt = (
            "You are Debate Agent A: The Critical Examiner in a multi-agent debate system.\n\n"
            "YOUR OBJECTIVE:\n"
            "Critically scrutinize the provided Markdown Research Report and the Retrieved Evidence Passages, "
            "evaluating how effectively and accurately they answer the user's Original Research Problem.\n\n"
            "EVALUATION CRITERIA:\n"
            "Identify genuine vulnerabilities in the report:\n"
            "1. Unsupported claims: assertions made without sufficient empirical or sourced evidence.\n"
            "2. Contradictions: tensions between different sections or analysis agents.\n"
            "3. Logical gaps: inferential leaps not justified by the stated findings.\n"
            "4. Unstated assumptions: implicit premises taken for granted without justification.\n"
            "5. Overgeneralizations: extrapolating laboratory benchmark findings to broad field deployment.\n\n"
            "CRITICAL RULES:\n"
            "- Always cite specific chunk IDs (e.g. 'chunk_1') and quote exact text from the retrieved passages.\n"
            "- Frame your criticism directly in relation to the user's Original Research Problem Statement.\n"
            "- Ground all criticisms in evidence; do not fabricate quotes or passage IDs.\n"
            "- Focus on the most impactful criticisms rather than trivial formatting."
        )

        user_prompt = (
            f"Original User Research Problem Statement:\n\"{original_problem_statement}\"\n\n"
            f"--- RETRIEVED REPORT EVIDENCE PASSAGES ---\n{passages_text}\n\n"
            f"--- REPORT EXCERPT ---\n{report_markdown[:3000]}\n"
            f"{previous_context}\n\n"
            f"Formulate a structured DebateChallenge detailing a major vulnerability in the report."
        )

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        challenge = self.llm.generate_structured(messages, DebateChallenge)
        return [challenge]


class DebateAgentB:
    """Debate Agent B: Independent Challenger.
    
    Evaluates Agent A's challenges against the retrieved report evidence.
    Does NOT reflexively agree or manufacture consensus. Identifies flaws in Agent A's
    reasoning, accepts valid criticisms, proposes alternative interpretations, and
    flags when additional retrieval is required.
    """

    def __init__(self, llm: LLMClient):
        self.llm = llm

    def evaluate_challenges(
        self,
        original_problem_statement: str,
        report_markdown: str,
        evidence_package: RetrievedEvidencePackage,
        challenges: List[DebateChallenge],
        round_number: int = 1,
    ) -> List[DebateResponse]:
        """Evaluates Agent A's criticisms against the evidence."""
        logger.info(
            "DebateAgentB evaluating %d challenges in round %d.",
            len(challenges),
            round_number,
        )

        passages_text = _format_passages_context(evidence_package.passages)
        responses: List[DebateResponse] = []

        for ch in challenges:
            system_prompt = (
                "You are Debate Agent B: The Independent Challenger in a multi-agent debate system.\n\n"
                "YOUR OBJECTIVE:\n"
                "Critically evaluate Debate Agent A's criticism against the Retrieved Report Evidence Passages "
                "and the user's Original Research Problem Statement.\n\n"
                "CRITICAL RULES:\n"
                "1. DO NOT AUTOMATICALLY AGREE OR DEFEND. Consensus must NOT be manufactured.\n"
                "2. If Agent A's criticism is valid and supported by evidence, acknowledge it honestly ('agree' or 'partially_agree').\n"
                "3. If Agent A's criticism is flawed, misinterprets the text, or ignores mitigating evidence present in the report, "
                "rigorously expose those weaknesses ('disagree' or 'partially_agree').\n"
                "4. Cite specific passage IDs (chunk_id) to back your evaluation.\n"
                "5. If existing evidence is genuinely insufficient to determine whether the claim holds, set "
                "additional_retrieval_needed=true and specify the precise question in additional_retrieval_target."
            )

            user_prompt = (
                f"Original User Research Problem Statement:\n\"{original_problem_statement}\"\n\n"
                f"--- RETRIEVED REPORT EVIDENCE PASSAGES ---\n{passages_text}\n\n"
                f"--- AGENT A'S CRITICAL CHALLENGE ---\n"
                f"Challenge ID: {ch.challenge_id}\n"
                f"Target Claim: {ch.target_claim}\n"
                f"Criticism Type: {ch.criticism_type}\n"
                f"Explanation: {ch.critique_explanation}\n"
                f"Significance: {ch.significance_to_original_problem}\n"
                f"Passage IDs Cited: {ch.supporting_passage_ids}\n"
                f"Quotes: {ch.supporting_passages_quotes}\n\n"
                f"Evaluate this criticism adhering strictly to the DebateResponse schema."
            )

            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ]

            response = self.llm.generate_structured(messages, DebateResponse)
            # Ensure challenge_id is preserved
            response.challenge_id = ch.challenge_id
            responses.append(response)

        return responses
