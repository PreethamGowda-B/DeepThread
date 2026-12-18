"""CLI Interface for the Multi-Agent Research System with Debate-Focused Hybrid RAG."""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.markdown import Markdown

from multi_agent_research.config import AppConfig, ConfigurationError
from multi_agent_research.graph.workflow import run_research
from multi_agent_research.llm.base import AuthenticationError, LLMError
from multi_agent_research.llm.factory import get_llm_client
from multi_agent_research.models import FinalReport, FinalReviewReport

console = Console()


def render_report_to_terminal(state: dict) -> None:
    """Formats and prints the research results, generated report, debate trace, and final review."""
    # 1. Refusal Check
    if state.get("is_refused"):
        console.print("\n")
        refusal_reason = state.get("refusal_reason", "Problem statement cannot be interpreted.")
        clarification = state.get(
            "clarification_request",
            "Please give me some more background information for that so I can properly investigate it."
        )
        problem_str = state.get("original_problem_statement") or state.get("research_question")
        console.print(
            Panel(
                f"[bold red]RESEARCH REQUEST STRICTLY REFUSED BY ORCHESTRATOR[/bold red]\n\n"
                f"[bold]Problem Statement:[/bold] [italic]\"{problem_str}\"[/italic]\n\n"
                f"[bold]Reason for Refusal:[/bold]\n{refusal_reason}\n\n"
                f"[bold yellow]Instructions for User:[/bold yellow]\n{clarification}",
                title="[bold red]Orchestrator Interpretation Refusal[/bold red]",
                subtitle="Execution Halted - Zero Research Tasks Initiated",
                border_style="red",
            )
        )
        return

    final_report: FinalReport | None = state.get("final_report")
    if not final_report:
        console.print("[bold red]No final report generated.[/bold red]")
        return

    problem_str = state.get("original_problem_statement") or final_report.research_question
    run_id = state.get("run_id", "N/A")

    # Title Banner
    console.print("\n")
    console.print(
        Panel(
            f"[bold green]Problem Statement: {problem_str}[/bold green]\n"
            f"[dim]Run Identifier: {run_id}[/dim]",
            title="[bold cyan]MULTI-AGENT RESEARCH SYSTEM WITH DEBATE-FOCUSED HYBRID RAG[/bold cyan]",
            subtitle="Parallel Agents → Dual Analyses → Markdown Synthesis → Hybrid RAG Debate → Final Review",
            border_style="green",
        )
    )

    # 2. Decomposed Tasks Table
    tasks = state.get("tasks", [])
    if tasks:
        task_table = Table(title="1. Decomposed Research Tasks (Executed in Parallel)", border_style="blue")
        task_table.add_column("Task ID", style="cyan", width=10)
        task_table.add_column("Focus Area", style="magenta", width=25)
        task_table.add_column("Description", style="white")
        for t in tasks:
            task_table.add_row(t.task_id, t.focus_area, t.description)
        console.print(task_table)

    # 3. Independent Analyses Comparison
    report_a = state.get("analysis_a_report")
    report_b = state.get("analysis_b_report")
    if report_a and report_b:
        analyses_table = Table(title="2. Independent Analyses Comparison", border_style="magenta")
        analyses_table.add_column("Attribute", style="bold", width=20)
        analyses_table.add_column("Analysis Agent A (Methodological)", style="cyan")
        analyses_table.add_column("Analysis Agent B (Operational/Critical)", style="green")

        analyses_table.add_row("Perspective", report_a.analytical_perspective, report_b.analytical_perspective)
        analyses_table.add_row("Summary", report_a.analysis_summary, report_b.analysis_summary)
        analyses_table.add_row(
            "Key Insights",
            "\n".join(f"• {f}" for f in report_a.main_findings[:3]),
            "\n".join(f"• {f}" for f in report_b.main_findings[:3]),
        )
        analyses_table.add_row(
            "Limitations Found",
            "\n".join(f"• {l}" for l in report_a.limitations_and_uncertainties[:2]),
            "\n".join(f"• {l}" for l in report_b.limitations_and_uncertainties[:2]),
        )
        console.print(analyses_table)

    # 4. Markdown Report Generated
    md_path = state.get("markdown_report_path", "N/A")
    console.print(
        Panel(
            f"[bold]Synthesized Markdown Report Saved To:[/bold] [cyan]{md_path}[/cyan]\n\n"
            f"[bold]Executive Summary:[/bold]\n{final_report.summary_of_findings}\n\n"
            f"[bold]Scope:[/bold] {final_report.scope}",
            title="[bold yellow]3. Consolidated Markdown Report (Ingested into RAG)[/bold yellow]",
            border_style="yellow",
        )
    )

    # 5. Hybrid RAG Retrieval Summary
    evidence_pkg = state.get("evidence_package")
    if evidence_pkg:
        rag_table = Table(title="4. Hybrid RAG Retrieval Evidence Passages (Qdrant + BM25 + RRF)", border_style="cyan")
        rag_table.add_column("Passage ID", style="bold cyan", width=12)
        rag_table.add_column("Location in Report", style="magenta", width=30)
        rag_table.add_column("Sem / KW Rank", style="yellow", width=14)
        rag_table.add_column("RRF Score", style="green", width=10)
        rag_table.add_column("Excerpt", style="white")

        for p in evidence_pkg.passages:
            sem_rank_str = str(p.semantic_rank) if p.semantic_rank is not None else "-"
            kw_rank_str = str(p.keyword_rank) if p.keyword_rank is not None else "-"
            excerpt = (p.content[:100] + "...") if len(p.content) > 100 else p.content
            rag_table.add_row(
                p.chunk_id,
                p.source_location,
                f"S:{sem_rank_str} | K:{kw_rank_str}",
                f"{p.rrf_score:.4f}",
                excerpt.replace("\n", " "),
            )
        console.print(rag_table)

    # 6. Debate Rounds Trace
    debate_rounds = state.get("debate_rounds", [])
    if debate_rounds:
        for r in debate_rounds:
            debate_table = Table(
                title=f"5. Debate Round {r.round_number}: Critical Examiner (A) vs Independent Challenger (B)",
                border_style="red",
            )
            debate_table.add_column("Agent A Challenge", style="yellow", width=45)
            debate_table.add_column("Agent B Evaluation & Position", style="cyan", width=45)
            debate_table.add_column("Cited Passages", style="magenta", width=15)

            for ch in r.challenges_from_a:
                resp = next((res for res in r.responses_from_b if res.challenge_id == ch.challenge_id), None)
                ch_text = (
                    f"[bold]{ch.target_claim}[/bold]\n"
                    f"Type: [italic]{ch.criticism_type}[/italic]\n"
                    f"Critique: {ch.critique_explanation}"
                )
                if resp:
                    resp_text = (
                        f"[bold]Position: {resp.position.upper()}[/bold]\n"
                        f"Reasoning: {resp.evaluation_reasoning}\n"
                    )
                    if resp.weaknesses_in_agent_a_reasoning:
                        resp_text += f"Agent A Flaw: [dim]{resp.weaknesses_in_agent_a_reasoning}[/dim]"
                    cited = ", ".join(ch.supporting_passage_ids + resp.supporting_passage_ids)
                else:
                    resp_text = "_No response recorded._"
                    cited = ", ".join(ch.supporting_passage_ids)

                debate_table.add_row(ch_text, resp_text, cited)

            console.print(debate_table)

    # 7. Post-Debate Final Review Report
    review: FinalReviewReport | None = state.get("final_review_report")
    if review:
        review_md = review.metadata.get("review_markdown_path", "N/A")
        review_table = Table(
            title=f"6. Orchestrator Post-Debate Final Review (Saved to: {review_md})",
            border_style="green",
        )
        review_table.add_column("Category", style="bold", width=25)
        review_table.add_column("Criticisms & Assessments", style="white")

        def _fmt_crit(crit_list):
            if not crit_list:
                return "_None recorded._"
            return "\n\n".join(
                f"• [bold]{c.criticism}[/bold]\n  Assessment: {c.reasoning}"
                for c in crit_list
            )

        review_table.add_row("Supported Criticisms", _fmt_crit(review.supported_criticisms))
        review_table.add_row("Partially Supported", _fmt_crit(review.partially_supported_criticisms))
        review_table.add_row("Rejected / Weakened", _fmt_crit(review.rejected_or_weakened_criticisms))
        review_table.add_row("Unresolved Disagreements", _fmt_crit(review.unresolved_disagreements))

        if review.recommended_report_improvements:
            review_table.add_row(
                "Recommended Improvements",
                "\n".join(f"• {imp}" for imp in review.recommended_report_improvements),
            )

        console.print(review_table)

        console.print(
            Panel(
                f"{review.final_assessment}\n\n"
                f"[bold green]Note:[/bold green] The original report `{md_path}` remains preserved unchanged.\n"
                f"[bold green]Review Report:[/bold green] `{review_md}`.",
                title="[bold green]Final Orchestrator Assessment[/bold green]",
                border_style="green",
            )
        )


def check_configuration(config: AppConfig) -> None:
    """Checks the configuration and tests connectivity to active LLM and Qdrant."""
    console.print(Panel("[bold]Validating Environment & Provider Configuration[/bold]", border_style="cyan"))
    console.print(f"Active Provider: [bold cyan]{config.active_provider_name}[/bold cyan]")
    console.print(f"Groq Model: [yellow]{config.groq_model}[/yellow] (Base: {config.groq_base_url})")
    console.print(f"Groq API Key Present: [{'green' if config.groq_api_key else 'dim'}]{'Yes' if config.groq_api_key else 'No'}[/]")
    console.print(f"Ollama API Key Present: [{'green' if config.ollama_api_key else 'dim'}]{'Yes' if config.ollama_api_key else 'No'}[/]")
    console.print(f"Qdrant Location: [magenta]{config.qdrant_location}[/magenta]")
    console.print(f"Search Provider: [magenta]{config.search_provider}[/magenta]")

    if config.use_mock_llm:
        console.print("[bold yellow]Mock mode is ENABLED (USE_MOCK_LLM=true).[/bold yellow]")
        return

    try:
        config.validate_for_execution()
        client = get_llm_client(config)
        models = client.list_available_models()
        console.print(f"[bold green]Successfully connected to {config.active_provider_name}![/bold green] Found {len(models)} models.")
        if models:
            sample = ", ".join(models[:6])
            console.print(f"Sample available models: [dim]{sample}[/dim]")
    except ConfigurationError as e:
        console.print(f"[bold red]Configuration Error:[/bold red]\n{e}")
    except AuthenticationError as e:
        console.print(f"[bold red]Authentication Error:[/bold red]\n{e}")
    except Exception as e:
        console.print(f"[bold red]Connection Error:[/bold red] {e}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Multi-Agent Research System with Debate-Focused Hybrid RAG using LangGraph and Groq API"
    )
    parser.add_argument(
        "-q", "--question",
        type=str,
        help="Research question or problem statement",
    )
    parser.add_argument(
        "-m", "--model",
        type=str,
        help="Override LLM model name (e.g. llama-3.3-70b-versatile, llama-3.1-8b-instant)",
    )
    parser.add_argument(
        "--rounds",
        type=int,
        default=None,
        help="Maximum debate rounds (default: 2)",
    )
    parser.add_argument(
        "--mock",
        action="store_true",
        help="Run using mock LLM for testing or demonstration",
    )
    parser.add_argument(
        "--check-config",
        action="store_true",
        help="Validate credentials and test connection to LLM API",
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable verbose debug logging",
    )

    args = parser.parse_args()

    # Configure logging
    log_level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(
        level=log_level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )

    # Load configuration
    raw_config = AppConfig.from_env()

    # Apply CLI overrides
    config = AppConfig(
        groq_api_key=raw_config.groq_api_key,
        groq_base_url=raw_config.groq_base_url,
        groq_model=args.model or raw_config.groq_model,
        groq_timeout=raw_config.groq_timeout,
        groq_max_retries=raw_config.groq_max_retries,
        ollama_api_key=raw_config.ollama_api_key,
        ollama_base_url=raw_config.ollama_base_url,
        ollama_model=args.model or raw_config.ollama_model,
        ollama_embedding_model=raw_config.ollama_embedding_model,
        ollama_timeout=raw_config.ollama_timeout,
        ollama_max_retries=raw_config.ollama_max_retries,
        qdrant_location=raw_config.qdrant_location,
        qdrant_url=raw_config.qdrant_url,
        qdrant_api_key=raw_config.qdrant_api_key,
        qdrant_collection_prefix=raw_config.qdrant_collection_prefix,
        rag_chunk_size=raw_config.rag_chunk_size,
        rag_chunk_overlap=raw_config.rag_chunk_overlap,
        rag_semantic_top_k=raw_config.rag_semantic_top_k,
        rag_keyword_top_k=raw_config.rag_keyword_top_k,
        rag_fused_top_k=raw_config.rag_fused_top_k,
        rrf_k=raw_config.rrf_k,
        max_expanded_passages=raw_config.max_expanded_passages,
        max_context_size_tokens=raw_config.max_context_size_tokens,
        max_debate_rounds=args.rounds or raw_config.max_debate_rounds,
        max_additional_retrieval_per_round=raw_config.max_additional_retrieval_per_round,
        search_provider=raw_config.search_provider,
        tavily_api_key=raw_config.tavily_api_key,
        max_research_tasks=raw_config.max_research_tasks,
        max_search_results_per_task=raw_config.max_search_results_per_task,
        reports_dir=raw_config.reports_dir,
        use_mock_llm=args.mock or raw_config.use_mock_llm,
    )

    if args.check_config:
        check_configuration(config)
        return

    # Prompt user for question if not supplied via CLI flag
    question = args.question
    if not question:
        console.print(
            Panel(
                "[bold cyan]Multi-Agent Research System with Debate-Focused Hybrid RAG[/bold cyan]\n"
                "Parallel Research Agents → Independent Analyses → Markdown Report Synthesis\n"
                "→ Hybrid Qdrant/BM25 Indexing → Dual Agent Retrieval Debate → Consolidated Final Review\n"
                "Orchestrated via LangGraph",
                border_style="cyan",
            )
        )
        try:
            question = console.input("[bold yellow]Enter your research question:[/bold yellow] ").strip()
        except (KeyboardInterrupt, EOFError):
            console.print("\n[dim]Aborted by user.[/dim]")
            sys.exit(0)

    if not question:
        console.print("[bold red]Error: No research question provided.[/bold red]")
        sys.exit(1)

    # Validate configuration before executing real pipeline
    try:
        config.validate_for_execution()
    except ConfigurationError as e:
        console.print(
            Panel(
                f"[bold red]Configuration Error[/bold red]\n\n{e}\n\n"
                f"[bold cyan]Tip:[/bold cyan] You can run with [green]--mock[/green] to test the full "
                f"multi-agent debate RAG workflow immediately without external API keys.",
                border_style="red",
            )
        )
        sys.exit(1)

    console.print(f"\n[bold]Initiating multi-agent research on:[/bold] [italic]{question}[/italic]\n")

    try:
        final_state = run_research(research_question=question, config=config)
        render_report_to_terminal(final_state)

    except AuthenticationError as e:
        console.print(Panel(f"[bold red]Authentication Error:[/bold red] {e}", border_style="red"))
        sys.exit(1)
    except LLMError as e:
        console.print(Panel(f"[bold red]LLM Error:[/bold red] {e}", border_style="red"))
        sys.exit(1)
    except Exception as e:
        console.print(Panel(f"[bold red]Workflow Error:[/bold red] {e}", border_style="red"))
        sys.exit(1)


if __name__ == "__main__":
    main()
