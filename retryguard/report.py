from rich.console import Console
from rich.table import Table
from rich.panel import Panel


console = Console()


def display_amplification(result: dict):

    console.rule("[bold cyan]Retry Amplification Analysis")

    summary = (
        f"Entrypoint: {result['entrypoint']}\n"
        f"Incoming requests: {result['original_requests']:,}\n"
        f"Baseline invocations: {result['total_baseline']:,}\n"
        f"Worst-case invocations: {result['total_attempts']:,}\n"
        f"Additional retry traffic: {result['total_retry_overhead']:,}\n"
        f"System amplification: {result['system_amplification']:.2f}x\n"
        f"Retry multiplier: {result['retry_multiplier']:.2f}x"
    )

    console.print(
        Panel(summary, title="System Summary", border_style="cyan")
    )

    table = Table(title="Service Amplification Ranking")

    table.add_column("Service", style="cyan")
    table.add_column("Baseline", justify="right")
    table.add_column("Attempts", justify="right")
    table.add_column("Amplification", justify="right")
    table.add_column("Retry Multiplier", justify="right")
    table.add_column("Risk")

    for item in result["service_results"]:

        factor = item["amplification"]

        if factor >= 20:
            risk = "[bold red]CRITICAL"
        elif factor >= 10:
            risk = "[red]HIGH"
        elif factor >= 3:
            risk = "[yellow]MEDIUM"
        else:
            risk = "[green]LOW"

        table.add_row(
            item["service"],
            f"{item['baseline_attempts']:,}",
            f"{item['attempts']:,}",
            f"{factor:.2f}x",
            f"{item['retry_multiplier']:.2f}x",
            risk
        )

    console.print(table)

    edges = Table(title="Dependency Traffic Analysis")

    edges.add_column("Source")
    edges.add_column("Target")
    edges.add_column("Max Attempts")
    edges.add_column("Total Traffic", justify="right")

    for edge in result["edge_traffic"]:

        edges.add_row(
            edge["source"],
            edge["target"],
            str(edge["max_attempts"]),
            f"{edge['attempts']:,}"
        )

    console.print(edges)

    console.print(
        "[dim]Risk labels are heuristic, not capacity-based. "
        "Results represent a theoretical worst-case upper bound.[/dim]"
    )
