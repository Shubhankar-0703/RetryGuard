import argparse
import csv
import json
from pathlib import Path

from rich.console import Console
from rich.table import Table

from retryguard.lab.comparative import (
    SCENARIOS,
    run_trial
)

from retryguard.lab.statistics import (
    summarize_trials,
    extract_metrics
)

from retryguard.lab.collector import (
    collect_resilience_metrics
)


console = Console()


def save_json(path, data):

    path.write_text(
        json.dumps(data, indent=4)
    )


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--mode",
        required=True,
        choices=["baseline", "protected"]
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
        default=3
    )

    parser.add_argument(
        "--scenario",
        choices=list(SCENARIOS),
        default=None
    )

    parser.add_argument(
        "--output-dir",
        default="experiments/comparative"
    )

    args = parser.parse_args()

    if min(
        args.requests,
        args.concurrency,
        args.trials
    ) < 1:

        parser.error(
            "Requests, concurrency and trials "
            "must be positive"
        )

    runtime = collect_resilience_metrics()

    if runtime["mode"] != args.mode:

        raise SystemExit(
            f"Requested {args.mode}, but lab is "
            f"running in {runtime['mode']} mode"
        )

    output = Path(args.output_dir) / args.mode

    output.mkdir(
        parents=True,
        exist_ok=True
    )

    scenarios = (
        [args.scenario]
        if args.scenario
        else list(SCENARIOS)
    )

    all_results = []
    summaries = {}

    for scenario in scenarios:

        results = []

        for trial in range(1, args.trials + 1):

            console.print(
                f"[cyan]{args.mode.upper()}[/cyan] | "
                f"{scenario} | "
                f"Trial {trial}/{args.trials}"
            )

            result = run_trial(
                scenario=scenario,
                mode=args.mode,
                trial=trial,
                requests=args.requests,
                concurrency=args.concurrency
            )

            results.append(result)
            all_results.append(result)

            save_json(
                output / f"{scenario}_trial_{trial}.json",
                result
            )

            performance = result["performance"]

            console.print(
                f"Success: "
                f"{performance['success_rate']}% | "
                f"Amplification: "
                f"{result['observed_amplification']:.2f}x"
            )

        summaries[scenario] = summarize_trials(
            results
        )

        save_json(
            output / f"{scenario}_summary.json",
            summaries[scenario]
        )

    prefix = args.scenario or "all"

    save_json(
        output / (f"{prefix}_suite_summary.json" if args.scenario else "all_summary.json"),
        summaries
    )

    rows = [
        {
            "mode": result["mode"],
            "scenario": result["scenario"],
            "trial": result["trial"],
            **extract_metrics(result)
        }
        for result in all_results
    ]

    with open(
        output / f"{prefix}_results.csv",
        "w",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=list(rows[0])
        )

        writer.writeheader()
        writer.writerows(rows)

    table = Table(
        title=f"{args.mode.upper()} Benchmark Summary"
    )

    for column in [
        "Scenario",
        "Success %",
        "Req/s",
        "P95 ms",
        "Amplification",
        "Retries",
        "Circuit Blocks"
    ]:
        table.add_column(column)

    for scenario, summary in summaries.items():

        table.add_row(
            scenario,
            f"{summary['success_rate']['mean']:.2f}",
            f"{summary['throughput']['mean']:.2f}",
            f"{summary['p95_ms']['mean']:.2f}",
            f"{summary['amplification']['mean']:.2f}x",
            f"{summary['total_retries']['mean']:.2f}",
            f"{summary['circuit_rejections']['mean']:.2f}"
        )

    console.print(table)

    console.print(
        f"Results saved to {output}"
    )


if __name__ == "__main__":
    main()
