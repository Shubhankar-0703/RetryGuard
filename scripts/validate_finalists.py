import argparse
import json
import statistics
import time

from dataclasses import asdict
from pathlib import Path

from rich.console import Console
from rich.table import Table

from retryguard.lab.lifecycle import LabLifecycle
from retryguard.lab.comparative import run_trial
from retryguard.lab.statistics import summarize_trials

from retryguard.resilience.settings import ResilienceSettings

from retryguard.optimization.engine import save_json
from retryguard.optimization.validation import (
    FULL_CRITERIA,
    evaluate_full_policy
)


console = Console()


def validate_candidate(
    candidate_id,
    settings,
    output,
    requests,
    concurrency,
    trials
):

    started = time.perf_counter()

    directory = output / candidate_id

    directory.mkdir(
        parents=True,
        exist_ok=False
    )

    save_json(
        directory / "settings.json",
        asdict(settings)
    )

    summaries = {}

    with LabLifecycle(
        settings,
        log_directory=directory / "logs"
    ):

        for scenario in FULL_CRITERIA:

            results = []
            goodput = []

            for number in range(1, trials + 1):

                result = run_trial(
                    scenario=scenario,
                    mode="protected",
                    trial=number,
                    requests=requests,
                    concurrency=concurrency
                )

                results.append(result)

                performance = result["performance"]

                goodput.append(
                    performance["successful"]
                    / performance["duration_seconds"]
                )

                save_json(
                    directory /
                    f"{scenario}_trial_{number}.json",
                    result
                )

                console.print(
                    f"{candidate_id} | "
                    f"{scenario} | "
                    f"Trial {number}/{trials} | "
                    f"Success: "
                    f"{performance['success_rate']:.2f}%"
                )

            summary = summarize_trials(results)

            summary["goodput"] = {
                "mean": statistics.mean(goodput),
                "min": min(goodput),
                "max": max(goodput),
                "stddev": (
                    statistics.stdev(goodput)
                    if len(goodput) > 1
                    else 0.0
                )
            }

            summaries[scenario] = summary

            save_json(
                directory /
                f"{scenario}_summary.json",
                summary
            )

    evaluation = evaluate_full_policy(summaries)

    result = {
        "candidate_id": candidate_id,
        "settings": asdict(settings),
        "workload": {
            "requests": requests,
            "concurrency": concurrency,
            "trials": trials
        },
        "summaries": summaries,
        "evaluation": evaluation,
        "duration_seconds": round(
            time.perf_counter() - started, 4
        )
    }

    save_json(
        directory / "all_summary.json",
        summaries
    )

    save_json(
        directory / "validation_result.json",
        result
    )

    return result


def display_results(results):

    table = Table(
        title="Finalist Validation Leaderboard"
    )

    for column in [
        "Candidate",
        "Mean Checks",
        "Strict Checks",
        "50% Success",
        "50% P95",
        "50% Amp",
        "Outage Amp",
        "Slow P95"
    ]:
        table.add_column(column)

    for result in results:

        evaluation = result["evaluation"]
        summaries = result["summaries"]

        partial = summaries["failure_50"]
        outage = summaries["failure_100"]
        slow = summaries["slow_database"]

        table.add_row(
            result["candidate_id"],
            f"{evaluation['mean_passed']}/7",
            f"{evaluation['worst_passed']}/7",
            f"{partial['success_rate']['mean']:.2f}%",
            f"{partial['p95_ms']['mean']:.2f}",
            f"{partial['amplification']['mean']:.2f}",
            f"{outage['amplification']['mean']:.2f}",
            f"{slow['p95_ms']['mean']:.2f}"
        )

    console.print(table)


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--input",
        default=(
            "experiments/search/grid_001/"
            "search_results.json"
        )
    )

    parser.add_argument(
        "--pareto",
        default=(
            "experiments/search/grid_001/"
            "pareto_report.json"
        )
    )

    parser.add_argument(
        "--output-dir",
        required=True
    )

    parser.add_argument(
        "--requests", type=int, default=100
    )

    parser.add_argument(
        "--concurrency", type=int, default=10
    )

    parser.add_argument(
        "--trials", type=int, default=5
    )

    parser.add_argument(
        "--candidate", default=None
    )

    args = parser.parse_args()

    if min(
        args.requests,
        args.concurrency,
        args.trials
    ) < 1:
        parser.error(
            "Workload parameters must be positive"
        )

    search_results = json.loads(
        Path(args.input).read_text()
    )

    pareto = json.loads(
        Path(args.pareto).read_text()
    )

    selected = {
        item["candidate_id"]
        for item in pareto["frontier"]
    }

    selected.add("candidate_012")

    if args.candidate:

        if args.candidate not in selected:
            parser.error("Unknown finalist")

        selected = {args.candidate}

    candidates = {
        item["candidate_id"]: item
        for item in search_results
        if item["status"] == "completed"
        and item["candidate_id"] in selected
    }

    if set(candidates) != selected:
        raise RuntimeError(
            "Missing finalist settings"
        )

    output = Path(args.output_dir)

    output.mkdir(
        parents=True,
        exist_ok=False
    )

    results = []

    for candidate_id in sorted(candidates):

        settings = ResilienceSettings(
            **candidates[candidate_id]["settings"]
        )

        console.rule(candidate_id)

        result = validate_candidate(
            candidate_id,
            settings,
            output,
            args.requests,
            args.concurrency,
            args.trials
        )

        results.append(result)

        save_json(
            output / "validation_results.json",
            results
        )

    display_results(results)

    console.print(
        f"\nResults saved to {output}"
    )


if __name__ == "__main__":
    main()
