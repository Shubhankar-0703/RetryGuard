import json
import csv
from pathlib import Path

from rich.console import Console
from rich.table import Table

from retryguard.lab.statistics import (
    compare_summaries
)


ROOT = Path("experiments/comparative")

console = Console()


def load_summary(mode):

    path = ROOT / mode / "all_summary.json"

    return json.loads(path.read_text())


def main():

    baseline = load_summary("baseline")
    protected = load_summary("protected")

    if set(baseline) != set(protected):
        raise ValueError("Scenario mismatch")

    comparisons = {}

    table = Table(
        title="RetryGuard Comparative Results"
    )

    for column in [
        "Scenario",
        "Baseline Amp",
        "Protected Amp",
        "Reduction %",
        "Baseline Success",
        "Protected Success"
    ]:
        table.add_column(column)

    rows = []

    for scenario in baseline:

        comparison = compare_summaries(
            baseline[scenario],
            protected[scenario]
        )

        comparisons[scenario] = comparison

        amp = comparison["amplification"]
        success = comparison["success_rate"]

        table.add_row(
            scenario,
            f"{amp['baseline']:.2f}x",
            f"{amp['protected']:.2f}x",
            f"{amp['reduction_percent']:.2f}%",
            f"{success['baseline']:.2f}%",
            f"{success['protected']:.2f}%"
        )

        for metric, values in comparison.items():

            rows.append({
                "scenario": scenario,
                "metric": metric,
                **values
            })

    console.print(table)

    (ROOT / "comparison.json").write_text(
        json.dumps(comparisons, indent=4)
    )

    with open(
        ROOT / "comparison.csv",
        "w",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=list(rows[0])
        )

        writer.writeheader()
        writer.writerows(rows)

    console.print(
        "[green]Comparison reports generated[/green]"
    )


if __name__ == "__main__":
    main()
