import argparse
import json
from pathlib import Path

from rich.console import Console
from rich.table import Table

console = Console()

parser = argparse.ArgumentParser()

parser.add_argument(
    "configuration",
    help="Configuration directory name"
)

args = parser.parse_args()

path = (
    Path("experiments/optimization")
    / args.configuration
    / "protected"
    / "all_summary.json"
)

data = json.loads(path.read_text())

criteria = {
    "healthy": [
        ("success_rate", ">=", 100)
    ],
    "failure_10": [
        ("success_rate", ">=", 99)
    ],
    "failure_50": [
        ("success_rate", ">=", 95),
        ("amplification", "<=", 10),
        ("p95_ms", "<=", 500)
    ],
    "failure_100": [
        ("amplification", "<=", 5)
    ],
    "slow_database": [
        ("p95_ms", "<=", 2000)
    ]
}

table = Table(
    title=f"Acceptance Report: {args.configuration}"
)

for column in [
    "Scenario",
    "Metric",
    "Target",
    "Actual",
    "Status"
]:
    table.add_column(column)

results = []

for scenario, checks in criteria.items():

    for metric, operator, target in checks:

        actual = data[scenario][metric]["mean"]

        if operator == ">=":
            passed = actual >= target
        else:
            passed = actual <= target

        results.append(passed)

        table.add_row(
            scenario,
            metric,
            f"{operator} {target}",
            f"{actual:.4f}",
            "[green]PASS[/green]"
            if passed
            else "[red]FAIL[/red]"
        )

console.print(table)

print(f"\nPassed: {sum(results)}/{len(results)}")

console.print(
    "[green]POLICY ACCEPTED[/green]"
    if all(results)
    else "[red]POLICY REQUIRES OPTIMIZATION[/red]"
)
