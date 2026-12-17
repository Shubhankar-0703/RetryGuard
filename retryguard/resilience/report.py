from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text


def display_recommendations(recommendations):

    console = Console()

    console.print(
        Panel.fit(
            "RetryGuard Resilience Recommendations",
            style="bold cyan"
        )
    )

    table = Table(show_lines=True)

    for column in [
        "Severity",
        "Rule",
        "Target",
        "Evidence",
        "Recommended Action"
    ]:
        table.add_column(column)

    colors = {
        "critical": "bold red",
        "high": "yellow",
        "medium": "cyan",
        "low": "green"
    }

    for item in recommendations:

        evidence = "\n".join(
            f"{key}: {value}"
            for key, value in item.evidence.items()
        )

        table.add_row(
            Text(
                item.severity.upper(),
                style=colors[item.severity]
            ),
            item.rule,
            item.target,
            evidence,
            item.action
        )

    console.print(table)

    console.print(
        f"\nTotal recommendations: {len(recommendations)}"
    )

    console.print(
        "Recommendations are heuristic and require validation.",
        style="dim"
    )


def display_policy_comparison(results):

    console = Console()

    table = Table(
        title="Theoretical Retry Policy Comparison"
    )

    for column in [
        "Retry Cap",
        "Original Attempts",
        "Proposed Attempts",
        "Amplification",
        "Avoided Attempts",
        "Reduction"
    ]:
        table.add_column(column)

    for result in results:

        table.add_row(
            str(result["retry_cap"]),
            str(result["before_attempts"]),
            str(result["after_attempts"]),
            f'{result["after_amplification"]}x',
            str(result["avoided_attempts"]),
            f'{result["reduction_percent"]}%'
        )

    console.print(table)

    console.print(
        "Static upper bounds, not measured performance.",
        style="dim"
    )
