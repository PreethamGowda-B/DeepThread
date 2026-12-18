"""Parallel Research Agent for executing focused investigations and querying search sources."""

from __future__ import annotations

import logging
from typing import List
from multi_agent_research.llm.base import LLMClient
from multi_agent_research.models import (
    EvidenceItem,
    ResearchResult,
    ResearchTask,
    SourceReference,
)
from multi_agent_research.search.base import ResearchSource, SearchResult

logger = logging.getLogger(__name__)


class ResearcherAgent:
    """Investigates a specific research task using external search sources and LLM synthesis."""

    def __init__(self, agent_id: str, llm: LLMClient, search_source: ResearchSource):
        self.agent_id = agent_id
        self.llm = llm
        self.search_source = search_source

    def execute_task(
        self,
        task: ResearchTask,
        research_question: str,
        max_search_results: int = 5,
    ) -> ResearchResult:
        """Executes research by querying external sources and structuring the findings."""
        logger.info("[%s] Beginning investigation for task '%s': %s", self.agent_id, task.task_id, task.title)
        
        # 1. Query external research source
        retrieved_results: List[SearchResult] = []
        queries_to_run = task.suggested_queries or [task.title, task.description]

        try:
            for query in queries_to_run[:2]:  # Run top 2 queries per task
                items = self.search_source.search(query, max_results=max_search_results)
                retrieved_results.extend(items)
        except Exception as e:
            logger.error("[%s] Search failed for task %s: %s", self.agent_id, task.task_id, e)

        # Format retrieved search context
        search_context_blocks = []
        sources_list: List[SourceReference] = []
        seen_urls = set()

        for item in retrieved_results:
            if item.url not in seen_urls:
                seen_urls.add(item.url)
                sources_list.append(
                    SourceReference(
                        title=item.title,
                        url=item.url,
                        snippet=item.snippet,
                        publication_date=item.publication_date,
                    )
                )
                search_context_blocks.append(
                    f"- Title: {item.title}\n"
                    f"  URL: {item.url}\n"
                    f"  Date: {item.publication_date or 'N/A'}\n"
                    f"  Snippet: {item.snippet}"
                )

        search_context_str = "\n".join(search_context_blocks) if search_context_blocks else "No external search snippets returned."

        # 2. Prompt LLM to synthesize research findings
        system_prompt = (
            f"You are Research Agent '{self.agent_id}'. Your role is to conduct an objective, evidence-based "
            f"investigation into your assigned research task.\n\n"
            f"IMPORTANT REQUIREMENTS:\n"
            f"1. Rely primarily on the provided search results and empirical evidence.\n"
            f"2. Explicitly distinguish between verified factual claims (backed by source URLs) and "
            f"unsupported assumptions or hypotheses (mark with is_assumption=true).\n"
            f"3. Identify clear limitations, methodological gaps, and uncertainties.\n"
            f"4. Never invent nonexistent sources or fabricate URLs."
        )

        user_prompt = (
            f"Overall Research Problem: \"{research_question}\"\n\n"
            f"Your Assigned Task:\n"
            f"- Task ID: {task.task_id}\n"
            f"- Title: {task.title}\n"
            f"- Focus Area: {task.focus_area}\n"
            f"- Objective: {task.description}\n\n"
            f"Retrieved External Search Results:\n"
            f"{search_context_str}\n\n"
            f"Provide your structured research result conforming strictly to the ResearchResult schema."
        )

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        try:
            result = self.llm.generate_structured(messages, ResearchResult)
            result.agent_id = self.agent_id
            result.task_id = task.task_id
            result.assigned_task = task.description
            # Merge external sources if not fully captured by LLM
            if not result.sources and sources_list:
                result.sources = sources_list
            result.status = "completed"
            logger.info("[%s] Completed task '%s' with %d findings.", self.agent_id, task.task_id, len(result.key_findings))
            return result
        except Exception as e:
            logger.error("[%s] Model synthesis failed for task %s: %s", self.agent_id, task.task_id, e)
            return ResearchResult(
                agent_id=self.agent_id,
                task_id=task.task_id,
                assigned_task=task.description,
                key_findings=[],
                supporting_evidence=[],
                sources=sources_list,
                limitations_and_uncertainties=[f"Investigation failed due to error: {e}"],
                status="failed",
                error_message=str(e),
            )
