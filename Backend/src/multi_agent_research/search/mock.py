"""Deterministic mock research source for testing and offline execution."""

from __future__ import annotations

from typing import List, Dict
from multi_agent_research.search.base import ResearchSource, SearchResult


class MockSearchSource(ResearchSource):
    """Provides predetermined, realistic search results based on keyword matching."""

    def __init__(self, custom_results: Dict[str, List[SearchResult]] | None = None):
        self.custom_results = custom_results or {}

    def search(self, query: str, max_results: int = 5) -> List[SearchResult]:
        q_lower = query.lower()

        # Check for custom configured results first
        for key, items in self.custom_results.items():
            if key.lower() in q_lower:
                return items[:max_results]

        # General domain-specific mock fixtures
        if "crop" in q_lower or "disease" in q_lower or "plant" in q_lower or "agricultur" in q_lower:
            mock_data = [
                SearchResult(
                    title="Deep Learning in Plant Pathology: Benchmarks and Real-World Evaluation",
                    url="https://doi.org/10.1016/j.compag.2024.108920",
                    snippet="Convolutional neural networks (CNNs) and vision transformers demonstrate over 96% accuracy on benchmark leaf datasets, but accuracy drops 18-25% in uncontrolled field lighting and mixed infection conditions.",
                    publication_date="2024-03-15",
                    source_name="mock_journal",
                ),
                SearchResult(
                    title="Edge AI and Multispectral Drone Imaging for Early Crop Blight Detection",
                    url="https://doi.org/10.1038/s41598-024-51201-4",
                    snippet="Lightweight MobileNetV4 and YOLOv10 architectures deployed on edge drones allow sub-millimeter leaf symptom detection before chlorosis becomes visible to human scouts.",
                    publication_date="2024-07-22",
                    source_name="mock_journal",
                ),
                SearchResult(
                    title="Dataset Bias and Generalization Challenges in Agricultural Computer Vision",
                    url="https://doi.org/10.3389/fpls.2023.1189432",
                    snippet="Over 70% of public plant disease datasets suffer from laboratory background bias, leading models to memorize background soil and pots rather than pathological lesions.",
                    publication_date="2023-11-10",
                    source_name="mock_journal",
                ),
                SearchResult(
                    title="Multimodal LLMs for Agronomic Diagnosis and Treatment Guidance",
                    url="https://arxiv.org/abs/2402.18942",
                    snippet="Combining visual leaf inspection with meteorological soil sensors and farmer dialogue significantly reduces false positive diagnostic rates in rural farm trials.",
                    publication_date="2024-02-28",
                    source_name="mock_arxiv",
                ),
            ]
            return mock_data[:max_results]

        # Generic fallback results
        return [
            SearchResult(
                title=f"Contemporary Empirical Overview: {query.title()}",
                url=f"https://research.org/topics/{query.replace(' ', '_')[:30]}",
                snippet=f"Recent experimental investigations regarding {query} demonstrate significant methodological evolution, highlighting trade-offs between precision and deployment complexity.",
                publication_date="2024-05-10",
                source_name="mock_general",
            ),
            SearchResult(
                title=f"Systemic Challenges and Future Directions in {query.title()}",
                url=f"https://doi.org/10.1000/mock.study.{abs(hash(query)) % 10000}",
                snippet=f"Critical analysis reveals key bottlenecks in data standardization, edge compute resource constraints, and cross-domain generalizability when applying modern algorithms to {query}.",
                publication_date="2023-12-01",
                source_name="mock_general",
            ),
        ][:max_results]
