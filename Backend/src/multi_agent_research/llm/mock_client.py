"""Deterministic mock LLM client and embedding client for offline execution and automated testing."""

from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List, Optional, Type, TypeVar
import numpy as np
from pydantic import BaseModel

from multi_agent_research.llm.base import EmbeddingClient, LLMClient
from multi_agent_research.models import (
    AnalysisReport,
    CriticismEvaluation,
    DebateChallenge,
    DebateFindings,
    DebateResponse,
    DebateRound,
    EvidenceItem,
    EvidencePassage,
    FinalReport,
    FinalReviewReport,
    ResearchResult,
    ResearchTask,
    RetrievedEvidencePackage,
    SourceReference,
    TaskDecomposition,
)

T = TypeVar("T", bound=BaseModel)


class MockEmbeddingClient(EmbeddingClient):
    """Generates deterministic pseudo-embeddings for testing and offline runs."""

    def __init__(self, dimension: int = 384):
        self._dim = dimension

    @property
    def embedding_dimension(self) -> int:
        return self._dim

    def get_embedding(self, text: str) -> List[float]:
        # Hash text to seed RNG for deterministic vector
        seed = int(hashlib.sha256(text.encode("utf-8")).hexdigest()[:8], 16)
        rng = np.random.default_rng(seed)
        vec = rng.standard_normal(self._dim)
        norm = float(np.linalg.norm(vec))
        if norm > 0:
            vec = vec / norm
        return vec.tolist()

    def get_embeddings(self, texts: List[str]) -> List[List[float]]:
        return [self.get_embedding(t) for t in texts]


class MockLLMClient(LLMClient):
    """Provides predetermined, contextually-relevant mock responses for testing."""


    def __init__(self, available_models: Optional[List[str]] = None):
        self._available_models = available_models or [
            "llama-3.3-70b-versatile",
            "llama-3.1-8b-instant",
            "mixtral-8x7b-32768",
            "gemma2-9b-it",
        ]

    def list_available_models(self) -> List[str]:
        return list(self._available_models)

    def verify_model_availability(self, model_name: Optional[str] = None) -> bool:
        return True

    def generate(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.2,
        json_mode: bool = False,
    ) -> str:
        prompt_text = " ".join(m.get("content", "") for m in messages)
        return f"Mock text response for prompt: {prompt_text[:60]}..."

    def generate_structured(
        self,
        messages: List[Dict[str, str]],
        schema: Type[T],
        temperature: float = 0.2,
    ) -> T:
        prompt_text = " ".join(m.get("content", "") for m in messages).lower()
        user_content = next((m.get("content", "").lower() for m in messages if m.get("role") == "user"), "")

        # 1. Task Decomposition
        if schema == TaskDecomposition:
            # Check for vague or refused prompts in user input
            vague_triggers = [
                "vague", "asdf", "stuff", "random things", "gibberish", "invalid problem",
                "improve it", "how does it work", "faster"
            ]
            if any(vt in user_content for vt in vague_triggers):
                return TaskDecomposition(
                    is_valid_problem=False,
                    refusal_reason=(
                        "The problem statement is too vague or underspecified to formulate a valid research investigation."
                    ),
                    clarification_request=(
                        "Please give me some more background information for that, such as specific domain objectives, "
                        "target variables, or intended scope."
                    ),
                    tasks=[],
                    rationale="Refused due to ambiguous problem statement.",
                )  # type: ignore

            data = TaskDecomposition(
                is_valid_problem=True,
                refusal_reason=None,
                clarification_request=None,
                tasks=[
                    ResearchTask(
                        task_id="task_1",
                        title="Prior Work and Algorithmic Architectures",
                        description="Investigate deep learning and computer vision architectures used for agricultural plant pathology.",
                        focus_area="prior_work_and_methods",
                        suggested_queries=[
                            "deep learning crop disease detection architectures",
                            "plant pathology CNN vision transformers benchmark",
                        ],
                    ),
                    ResearchTask(
                        task_id="task_2",
                        title="Field Deployment and Edge Sensing",
                        description="Examine multispectral imaging, drone platforms, and lightweight edge models in active farm environments.",
                        focus_area="field_deployment_evidence",
                        suggested_queries=[
                            "edge AI agricultural drone disease detection",
                            "multispectral mobile leaf disease monitoring field trials",
                        ],
                    ),
                    ResearchTask(
                        task_id="task_3",
                        title="Dataset Limitations and Generalization Barriers",
                        description="Investigate dataset bias, laboratory vs field discrepancies, and environmental interference.",
                        focus_area="limitations_and_challenges",
                        suggested_queries=[
                            "crop disease dataset bias laboratory vs field",
                            "plant pathology computer vision generalization challenges",
                        ],
                    ),
                ],
                rationale="Decomposes the core inquiry into baseline algorithmic capabilities, practical field sensing evidence, and critical generalization challenges.",
            )
            return data  # type: ignore

        # 2. Research Result
        if schema == ResearchResult:
            task_id = "task_1"
            if "task_2" in prompt_text:
                task_id = "task_2"
            elif "task_3" in prompt_text:
                task_id = "task_3"

            source_by_task = {
                "task_1": SourceReference(
                    title="Deep Learning Architectures for Automated Plant Pathology Benchmarks",
                    url="https://doi.org/10.1016/j.compag.2024.108920",
                    snippet="Evaluation across laboratory leaf datasets yields high diagnostic fidelity.",
                    publication_date="2024-03-15",
                ),
                "task_2": SourceReference(
                    title="Edge AI and Multispectral Drone Sensing in Active Farm Trials",
                    url="https://doi.org/10.1038/s41598-024-51201-4",
                    snippet="Lightweight MobileNetV4 and YOLOv10 models enable real-time edge inference.",
                    publication_date="2024-07-22",
                ),
                "task_3": SourceReference(
                    title="Dataset Bias and Cross-Domain Generalization in Agricultural Vision",
                    url="https://doi.org/10.3389/fpls.2023.1189432",
                    snippet="Laboratory background bias degrades field generalization by 18-25%.",
                    publication_date="2023-11-10",
                ),
            }

            data = ResearchResult(
                agent_id=f"research_agent_{task_id}",
                task_id=task_id,
                assigned_task=f"Investigation for {task_id}",
                key_findings=[
                    f"Finding 1 for {task_id}: Contemporary models demonstrate significant analytical improvements.",
                    f"Finding 2 for {task_id}: Edge-optimized neural networks achieve acceptable frame rates on mobile hardware.",
                ],
                supporting_evidence=[
                    EvidenceItem(
                        claim=f"High classification performance reported across controlled public benchmarks for {task_id}.",
                        source_url=source_by_task[task_id].url,
                        confidence="high",
                        is_assumption=False,
                    ),
                    EvidenceItem(
                        claim="Hypothetically, models may generalize across unseen tropical microclimates.",
                        source_url=None,
                        confidence="low",
                        is_assumption=True,
                    ),
                ],
                sources=[source_by_task[task_id]],
                limitations_and_uncertainties=[
                    "High sensitivity to varied natural ambient lighting and shadow occlusion.",
                    "Lack of standardized longitudinal field evaluation data.",
                ],
                status="completed",
                error_message=None,
            )
            return data  # type: ignore

        # 3. Independent Analysis Report
        if schema == AnalysisReport:
            system_content = next(
                (m.get("content", "").lower() for m in messages if m.get("role") == "system"),
                "",
            )
            target_text = system_content if system_content else prompt_text
            is_agent_b = "agent b" in target_text or "perspective b" in target_text

            if not is_agent_b:
                # Analysis Agent A: Technical & Methodological Rigor
                data = AnalysisReport(
                    analyst_id="Analysis Agent A",
                    analytical_perspective="Technical Rigor, Evidence Quality & Methodological Relationships",
                    analysis_summary="Technical evaluation confirms robust model performance on standardized benchmarks, but highlights that laboratory dataset bias weakens claims of generalizability.",
                    main_findings=[
                        "Vision transformers and CNNs exhibit high mathematical feature extraction capability on uniform backgrounds.",
                        "Methodological rigor is compromised by over-reliance on synthetic lighting in existing training sets.",
                    ],
                    relationships_between_findings=[
                        "High benchmark accuracy directly correlates with dataset homogeneity rather than true biological diagnostic robustness.",
                    ],
                    evidence_evaluations=[
                        "Evidence regarding laboratory accuracy is strong and peer-reviewed.",
                        "Evidence regarding real-time drone deployment is moderate, with small sample cohorts.",
                    ],
                    limitations_and_uncertainties=[
                        "Current literature lacks cross-validation on multi-pathogen co-infections.",
                    ],
                    unresolved_questions=[
                        "What is the quantitative degradation rate of MobileNet models when transferred from dry to humid tropical canopies?",
                    ],
                )
            else:
                # Analysis Agent B: Practical Limitations, Operational Constraints & Critical Perspectives
                data = AnalysisReport(
                    analyst_id="Analysis Agent B",
                    analytical_perspective="Operational Feasibility, Edge Deployment & Practical Agronomic Realities",
                    analysis_summary="Operational assessment emphasizes severe logistical barriers for smallholder farmers, including edge compute thermal throttling, connectivity dead zones, and prohibitive drone maintenance.",
                    main_findings=[
                        "Economic and battery constraints severely limit the operational utility of continuous aerial drone scanning.",
                        "Farmer adoption relies on interpretable recommendations, whereas current models only return raw diagnostic probability scores.",
                    ],
                    relationships_between_findings=[
                        "High model compute requirements directly clash with rural farm power and connectivity infrastructure.",
                    ],
                    evidence_evaluations=[
                        "Cost-benefit analyses for smallholder agriculture are largely absent from the submitted evidence base.",
                    ],
                    limitations_and_uncertainties=[
                        "Uncertainty remains regarding farmer willingness to trust black-box automated intervention advice.",
                    ],
                    unresolved_questions=[
                        "How can low-cost offline edge devices handle localized pesticide prescription regulations without cloud connectivity?",
                    ],
                )
            return data  # type: ignore

        # 4. Final Consolidated Report
        if schema == FinalReport:
            data = FinalReport(
                research_question="How can artificial intelligence improve crop disease detection?",
                scope="Synthesis of deep learning architectures, field edge sensing, dataset generalization, and operational feasibility.",
                summary_of_findings=(
                    "Artificial intelligence substantially improves crop disease detection through convolutional "
                    "neural networks, vision transformers, and edge-deployable sensors. However, effectiveness in production "
                    "is bounded by dataset bias and deployment constraints."
                ),
                analysis_a_findings=[
                    "High algorithmic accuracy on public datasets masks vulnerability to variable natural lighting and shadows.",
                    "Laboratory benchmark success does not guarantee transferability to wild crop fields.",
                ],
                analysis_b_findings=[
                    "Economic costs of drone hardware and edge inference devices hinder smallholder farmer adoption.",
                    "Actionable agronomic guidance is needed beyond raw classification probabilities.",
                ],
                areas_of_agreement=[
                    "Both analyses agree that laboratory benchmarks overestimate true field reliability.",
                    "Both analyses emphasize that lighting, weather variations, and occlusions present significant hurdles.",
                ],
                differences_in_interpretation=[
                    "Analysis A attributes deployment barriers primarily to methodological dataset bias and feature extraction limits.",
                    "Analysis B attributes deployment barriers primarily to operational economics, hardware power constraints, and farmer usability.",
                ],
                supporting_sources=[
                    SourceReference(
                        title="Benchmark Study in Automated Pathology",
                        url="https://doi.org/10.1016/j.compag.2024.108920",
                        snippet="Evaluation across laboratory leaf datasets yields high diagnostic fidelity.",
                        publication_date="2024-03-15",
                    )
                ],
                limitations_and_unresolved_questions=[
                    "Absence of standardized longitudinal field testing across diverse global climates.",
                    "Unresolved question of viable business models for small-scale agrarian deployment.",
                ],
                metadata={
                    "tasks_executed": 3,
                    "analyses_conducted": 2,
                    "mode": "mock_evaluation",
                },
            )
            return data  # type: ignore

        # 5. Debate Challenge (Debate Agent A - Critical Examiner)
        if schema == DebateChallenge:
            data = DebateChallenge(
                challenge_id="challenge_1",
                target_claim="High classification performance reported across controlled benchmarks translates to production efficacy.",
                criticism_type="unstated_assumption",
                critique_explanation=(
                    "The report conflates laboratory benchmark metrics with real-world in-field disease diagnosis, "
                    "relying on the unstated assumption that uniform laboratory illumination reflects variable farm conditions."
                ),
                significance_to_original_problem="Directly impacts whether AI can reliably improve crop disease detection in actual farm settings.",
                supporting_passage_ids=["chunk_1"],
                supporting_passages_quotes=["Evaluation across laboratory leaf datasets yields high diagnostic fidelity."],
                confidence_level="strongly_supported",
                proposed_remedy="Explicitly distinguish between controlled laboratory accuracy and field-tested diagnostic robustness.",
            )
            return data  # type: ignore

        # 6. Debate Response (Debate Agent B - Independent Challenger)
        if schema == DebateResponse:
            data = DebateResponse(
                challenge_id="challenge_1",
                position="partially_agree",
                evaluation_reasoning=(
                    "Agent A correctly identifies that laboratory datasets underestimate field variance. "
                    "However, Agent A overlooks that section 3 explicitly notes drone multispectral sensors mitigate some shadow occlusions."
                ),
                weaknesses_in_agent_a_reasoning="Overstates total failure risk without accounting for multispectral compensation mechanisms.",
                supporting_passage_ids=["chunk_2"],
                additional_retrieval_needed=False,
                additional_retrieval_target=None,
                remaining_uncertainty="Quantitative performance gap between RGB cameras and multispectral sensors in field environments.",
            )
            return data  # type: ignore

        # 7. Final Review Report (Orchestrator Post-Debate Consolidation)
        if schema == FinalReviewReport:
            data = FinalReviewReport(
                research_run_id="run_mock_test",
                original_problem_statement="How can artificial intelligence improve crop disease detection?",
                markdown_report_path="reports/report_mock_test.md",
                review_summary=(
                    "Post-debate evaluation confirms the synthesis report is sound in algorithmic scope, "
                    "but requires explicit qualification regarding laboratory bias vs real-world field conditions."
                ),
                supported_criticisms=[
                    CriticismEvaluation(
                        criticism="The report initially treats laboratory benchmark metrics as representative of field accuracy.",
                        status="supported",
                        relevant_passages=["Section: Methodological Findings", "chunk_1"],
                        reasoning="Evidence clearly demonstrates significant performance drops under wild lighting.",
                        significance_to_problem="Critical to assessing true operational viability for farmers.",
                    )
                ],
                partially_supported_criticisms=[
                    CriticismEvaluation(
                        criticism="Drone sensing is economically unviable across all agricultural settings.",
                        status="partially_supported",
                        relevant_passages=["Section: Field Deployment", "chunk_2"],
                        reasoning="While high for smallholders, drone sensing is economically viable for industrial monocultures.",
                        significance_to_problem="Clarifies target demographic applicability.",
                    )
                ],
                rejected_or_weakened_criticisms=[
                    CriticismEvaluation(
                        criticism="Computer vision is fundamentally unsuited for plant pathology.",
                        status="rejected_or_weakened",
                        relevant_passages=["Section: Technical Methods", "chunk_1"],
                        reasoning="Empirical evidence consistently shows vision transformers outperform manual human inspection in controlled trials.",
                        significance_to_problem="Rejects overly pessimistic dismissal of the core AI capability.",
                    )
                ],
                unresolved_disagreements=[
                    CriticismEvaluation(
                        criticism="Whether lightweight MobileNet models can run fully offline without cloud edge synchronization.",
                        status="unresolved_disagreement",
                        relevant_passages=["Section: Edge Sensing", "chunk_3"],
                        reasoning="Agent A asserts local memory limits prevent multi-disease models; Agent B cites quantization advances.",
                        significance_to_problem="Determines network connectivity requirements in remote rural regions.",
                    )
                ],
                missing_information_and_gaps=[
                    "Lack of longitudinal multi-season disease detection data across diverse biomes.",
                    "Regulatory frameworks regarding automated pesticide prescription.",
                ],
                recommended_report_improvements=[
                    "Add dedicated section distinguishing laboratory benchmarks from field trial metrics.",
                    "Provide explicit hardware requirement guidelines for edge-based classification.",
                ],
                final_assessment=(
                    "The consolidated report is methodologically informative and valuable, with the crucial caveat "
                    "that real-world field deployment requires addressing environmental variance and economic accessibility."
                ),
                metadata={"rounds_analyzed": 2, "evaluator": "orchestrator_debate_synthesis"},
            )
            return data  # type: ignore

        raise ValueError(f"MockLLMClient does not support schema {schema}")
