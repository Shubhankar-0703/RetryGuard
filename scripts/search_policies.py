import argparse

from datetime import datetime, timezone
from pathlib import Path

from rich.console import Console
from rich.table import Table

from retryguard.optimization.search_space import (
    SearchSpace
)

from retryguard.optimization.engine import (
    OptimizationEngine
)


console = Console()


def display_result(result):

    candidate_id = result["candidate_id"]

    if result["status"] == "error":

        console.print(
            f"[red]{candidate_id}: ERROR[/red]"
        )

        console.print(result["error"])

        return

    evaluation = result["evaluation"]

    success = result["summaries"][
        "failure_50"
    ]["success_rate"]["mean"]

    status = (
        "[green]PASS[/green]"
        if evaluation["feasible"]
        else "[red]FAIL[/red]"
    )

    console.print(
        f"{candidate_id} | "
        f"Success: {success:.2f}% | "
        f"Checks: {evaluation['passed']}/"
        f"{evaluation['total']} | "
        f"{status} | "
        f"{result['duration_seconds']:.2f}s"
    )


def display_leaderboard(results):

    table = Table(
        title="Policy Screening Leaderboard"
    )

    for column in [
        "Candidate",
        "Success %",
        "P95 ms",
        "50% Amp",
        "Outage Amp",
        "Status"
    ]:

        table.add_column(column)

    completed = [
        result
        for result in results
        if result["status"] == "completed"
    ]

    completed.sort(
        key=lambda result: (
            not result["evaluation"]["feasible"],

            -result["summaries"]["failure_50"][
                "success_rate"
            ]["mean"],

            result["summaries"]["failure_100"][
                "amplification"
            ]["mean"],

            result["summaries"]["failure_50"][
                "p95_ms"
            ]["mean"]
        )
    )

    for result in completed:

        partial = result["summaries"][
            "failure_50"
        ]

        outage = result["summaries"][
            "failure_100"
        ]

        table.add_row(
            result["candidate_id"],

            f"{partial['success_rate']['mean']:.2f}",

            f"{partial['p95_ms']['mean']:.2f}",

            f"{partial['amplification']['mean']:.2f}",

            f"{outage['amplification']['mean']:.2f}",

            "[green]PASS[/green]"
            if result["evaluation"]["feasible"]
            else "[red]FAIL[/red]"
        )

    console.print(table)

    feasible = sum(
        result["evaluation"]["feasible"]
        for result in completed
    )

    console.print(
        f"\nCompleted: {len(completed)}/{len(results)}"
    )

    console.print(
        f"Feasible candidates: {feasible}"
    )

    console.print(
        f"Errors: {len(results) - len(completed)}"
    )


def main():

    parser = argparse.ArgumentParser(
        description="Automated RetryGuard policy search"
    )

    parser.add_argument(
        "--requests",
        type=int,
        default=100
    )

    parser.add_argument(
        "--concurrency",
        type=int,
        default=10
    )

    parser.add_argument(
        "--trials",
        type=int,
        default=1
    )

    parser.add_argument(
        "--candidate",
        default=None
    )

    parser.add_argument(
        "--output-dir",
        default=None
    )

    args = parser.parse_args()

    candidates = list(
        SearchSpace().generate()
    )

    if args.candidate:

        candidates = [
            candidate
            for candidate in candidates
            if candidate.candidate_id
            == args.candidate
        ]

        if not candidates:

            parser.error("Unknown candidate ID")

    timestamp = datetime.now(
        timezone.utc
    ).strftime("%Y%m%d_%H%M%S_%f")

    output = (
        args.output_dir
        or f"experiments/search/{timestamp}"
    )

    console.print(
        "[bold cyan]RetryGuard Automated Policy Search[/bold cyan]"
    )

    console.print(
        f"Candidates: {len(candidates)}"
    )

    console.print(
        f"Trials per scenario: {args.trials}"
    )

    console.print(
        f"Output: {output}\n"
    )

    engine = OptimizationEngine(
        output_directory=output,
        requests=args.requests,
        concurrency=args.concurrency,
        trials=args.trials
    )

    results = engine.run(
        candidates,
        on_result=display_result
    )

    display_leaderboard(results)

    console.print(
        f"\nResults saved to "
        f"{Path(output) / 'search_results.json'}"
    )

    return (
        1
        if any(
            r["status"] == "error"
            for r in results
        )
        else 0
    )


if __name__ == "__main__":

    raise SystemExit(main())
