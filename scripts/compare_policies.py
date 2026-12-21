import json
from pathlib import Path

from rich.console import Console
from rich.table import Table

console = Console()

sources = {
    "Baseline": Path(
        "experiments/comparative/baseline"
    ),
    "Original": Path(
        "experiments/comparative/protected"
    )
}

root = Path("experiments/optimization")

for directory in sorted(root.glob("config_*")):
    sources[directory.name.upper()] = (
        directory / "protected"
    )

results = {}

for name, directory in sources.items():

    path = directory / "failure_50_summary.json"

    if not path.exists():
        continue

    data = json.loads(path.read_text())

    results[name] = data.get("failure_50", data)

metrics = [
    ("Success %", "success_rate"),
    ("Throughput", "throughput"),
    ("Average latency", "average_latency_ms"),
    ("P95 latency", "p95_ms"),
    ("P99 latency", "p99_ms"),
    ("Amplification", "amplification"),
    ("Retries", "total_retries"),
    ("Circuit blocks", "circuit_rejections"),
    ("Budget blocks", "budget_rejections")
]

table = Table(title="Resilience Policy Comparison")

table.add_column("Metric")

for name in results:
    table.add_column(name)

for label, metric in metrics:

    table.add_row(
        label,
        *[
            f"{data[metric]['mean']:.2f}"
            for data in results.values()
        ]
    )

console.print(table)

acceptance = Table(title="Acceptance Criteria")

for column in [
    "Configuration",
    "Success >= 95%",
    "Amp <= 10x",
    "P95 <= 500ms",
    "Overall"
]:
    acceptance.add_column(column)


def status(passed):
    return (
        "[green]PASS[/green]"
        if passed
        else "[red]FAIL[/red]"
    )


for name, data in results.items():

    checks = [
        data["success_rate"]["mean"] >= 95,
        data["amplification"]["mean"] <= 10,
        data["p95_ms"]["mean"] <= 500
    ]

    acceptance.add_row(
        name,
        *[status(check) for check in checks],
        status(all(checks))
    )

console.print(acceptance)
