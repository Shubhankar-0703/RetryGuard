import argparse
import json

from pathlib import Path

from rich.console import Console
from rich.table import Table

from retryguard.optimization.engine import save_json

from retryguard.optimization.pareto import (
    find_pareto_frontier,
    analyze_dominance
)


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--input",
        required=True
    )

    args = parser.parse_args()

    path = Path(args.input)

    results = json.loads(path.read_text())

    frontier = find_pareto_frontier(results)

    analysis = analyze_dominance(results)

    console = Console()

    table = Table(title="Pareto Optimal Policies")

    for column in [
        "Candidate",
        "Threshold",
        "Recovery",
        "Ratio",
        "Backoff",
        "Success %",
        "P95 ms",
        "Partial Amp",
        "Outage Amp"
    ]:
        table.add_column(column)

    for candidate in frontier:

        settings = candidate["settings"]
        obj = candidate["objectives"]

        table.add_row(
            candidate["candidate_id"],
            str(settings["failure_threshold"]),
            str(settings["recovery_timeout"]),
            str(settings["retry_ratio"]),
            str(settings["base_delay_ms"]),
            f"{100-obj['failure_rate']:.2f}",
            f"{obj['p95_ms']:.2f}",
            f"{obj['partial_amplification']:.2f}",
            f"{obj['outage_amplification']:.2f}"
        )

    console.print(table)

    dominance_table = Table(
        title="Candidate Dominance Analysis"
    )

    for column in [
        "Candidate",
        "Dominated By",
        "Status"
    ]:
        dominance_table.add_column(column)

    for item in analysis:

        dominance_table.add_row(
            item["candidate_id"],
            ", ".join(item["dominated_by"]) or "-",
            "[green]PARETO OPTIMAL[/green]"
            if item["pareto_optimal"]
            else "[dim]DOMINATED[/dim]"
        )

    console.print(dominance_table)

    report = {
        "total_candidates": len(results),
        "feasible_candidates": len(analysis),
        "pareto_candidates": len(frontier),
        "frontier": frontier,
        "dominance_analysis": analysis
    }

    output = path.parent / "pareto_report.json"

    save_json(output, report)

    print("\nTotal candidates:", len(results))
    print("Feasible candidates:", len(analysis))
    print("Pareto optimal candidates:", len(frontier))
    print("Report saved:", output)


if __name__ == "__main__":
    main()
