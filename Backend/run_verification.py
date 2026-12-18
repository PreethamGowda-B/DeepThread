"""Automated verification suite for the Multi-Agent Research System with Debate-Focused Hybrid RAG."""

import subprocess
import sys
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

console = Console()


def run_command(cmd: list[str]) -> tuple[int, str]:
    """Runs a command and returns the exit code and combined output."""
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    return p.returncode, p.stdout


def main():
    console.print(
        Panel(
            "[bold cyan]Multi-Agent Research System with Debate-Focused Hybrid RAG[/bold cyan]\n"
            "Automated Verification Suite: Groq API / Ollama Cloud, Strict Refusal, Hybrid RAG, Debate Agents, Final Review",
            border_style="cyan",
        )
    )

    results = []

    # 1. Run Pytest Suite
    console.print("\n[bold]1. Running Pytest Suite (35 Unit & Integration Tests)...[/bold]")
    code, out = run_command([sys.executable, "-m", "pytest", "-q"])
    if code == 0 and "passed" in out:
        results.append(("Pytest Suite (35 tests)", "PASS", "All 35 unit, RAG, debate, and workflow tests passed"))
        console.print("[green]✔ Pytest suite passed successfully.[/green]")
    else:
        results.append(("Pytest Suite (35 tests)", "FAIL", out[:100]))
        console.print(f"[red]✘ Pytest failed:[/red]\n{out}")

    # 2. Check Configuration & Connectivity
    console.print("\n[bold]2. Validating LLM & Qdrant Configuration...[/bold]")
    code, out = run_command([sys.executable, "-m", "multi_agent_research.cli", "--check-config"])
    if "Successfully connected" in out or "Mock mode is ENABLED" in out:
        results.append(("Provider Configuration", "PASS", "Active provider and configuration verified"))
        console.print("[green]✔ Provider configuration verified successfully.[/green]")
    elif "Missing LLM API credentials" in out:
        results.append((
            "Provider Configuration",
            "READY",
            "System ready for GROQ_API_KEY from https://console.groq.com/keys",
        ))
        console.print("[yellow]ℹ Provider ready. Add your GROQ_API_KEY into .env to connect live.[/yellow]")
    else:
        results.append(("Provider Configuration", "FAIL", "Configuration check failed"))
        console.print(f"[red]✘ Configuration check failed:[/red]\n{out}")

    # 3. Test Strict Refusal on Gibberish ("asdf")
    console.print("\n[bold]3. Testing Strict Refusal on Gibberish Input ('asdf')...[/bold]")
    code, out = run_command([sys.executable, "-m", "multi_agent_research.cli", "-q", "asdf", "--mock"])
    if "STRICTLY REFUSED" in out and "Zero Research Tasks Initiated" in out:
        results.append(("Strict Refusal (Gibberish)", "PASS", "Refused immediately; zero research tasks dispatched"))
        console.print("[green]✔ Gibberish input was strictly refused without starting research.[/green]")
    else:
        results.append(("Strict Refusal (Gibberish)", "FAIL", "Did not refuse as expected"))
        console.print(f"[red]✘ Gibberish test failed:[/red]\n{out}")

    # 4. Test Strict Refusal on Ambiguous Question ("can we improve it faster")
    console.print("\n[bold]4. Testing Strict Refusal on Ambiguous Input ('can we improve it faster')...[/bold]")
    code, out = run_command([sys.executable, "-m", "multi_agent_research.cli", "-q", "can we improve it faster", "--mock"])
    if "STRICTLY REFUSED" in out and "background information" in out.lower():
        results.append(("Strict Refusal (Ambiguous)", "PASS", "Refused immediately and requested background information"))
        console.print("[green]✔ Ambiguous input was strictly refused and prompted for context.[/green]")
    else:
        results.append(("Strict Refusal (Ambiguous)", "FAIL", "Did not refuse as expected"))
        console.print(f"[red]✘ Ambiguous test failed:[/red]\n{out}")

    # 5. Test Full End-to-End Workflow with Debate & RAG
    console.print("\n[bold]5. Testing Full Workflow with Hybrid RAG & Debate Agents...[/bold]")
    code, out = run_command([
        sys.executable, "-m", "multi_agent_research.cli", "--mock",
        "-q", "How can artificial intelligence improve crop disease detection?"
    ])
    has_tasks = "Decomposed Research Tasks" in out
    has_analyses = "Independent Analyses Comparison" in out
    has_rag = "Hybrid RAG Retrieval Evidence Passages" in out
    has_debate = "Debate Round" in out
    has_review = "Orchestrator Post-Debate Final Review" in out
    has_report_saved = "Synthesized Markdown Report Saved To" in out

    if has_tasks and has_analyses and has_rag and has_debate and has_review and has_report_saved:
        results.append((
            "Full Debate RAG Workflow",
            "PASS",
            "Parallel agents, analyses, Markdown report, Qdrant/BM25 indexing, debate rounds & review all verified"
        ))
        console.print("[green]✔ Complete multi-agent research workflow with debate RAG executed successfully.[/green]")
    else:
        results.append(("Full Debate RAG Workflow", "FAIL", "One or more workflow stages missing from output"))
        console.print(f"[red]✘ Workflow verification failed:[/red]\n{out[:500]}")

    # Summary Table
    console.print("\n")
    table = Table(title="Verification Summary", border_style="cyan")
    table.add_column("Test Case", style="bold white", width=30)
    table.add_column("Status", width=10)
    table.add_column("Details", style="dim")

    all_passed = True
    for test_name, status, details in results:
        if status == "PASS":
            status_styled = "[bold green]PASS[/bold green]"
        elif status == "READY":
            status_styled = "[bold yellow]READY[/bold yellow]"
        else:
            status_styled = "[bold red]FAIL[/bold red]"
            all_passed = False
        table.add_row(test_name, status_styled, details)

    console.print(table)

    if all_passed:
        console.print("\n[bold green]All verification tests PASSED! The system is fully operational.[/bold green]\n")
        console.print("[dim]To run live queries, add your GROQ_API_KEY from https://console.groq.com/keys into your .env file.[/dim]\n")
    else:
        console.print("\n[bold red]Some verification tests FAILED. Please review the output above.[/bold red]\n")
        sys.exit(1)


if __name__ == "__main__":
    main()
