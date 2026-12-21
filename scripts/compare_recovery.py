import json
import statistics

from pathlib import Path

from rich.console import Console
from rich.table import Table


root = Path("experiments/recovery")

console = Console()

table = Table(title="Repeated Recovery Validation")

for column in [
    "Metric",
    "Candidate 004",
    "Candidate 012"
]:
    table.add_column(column)


reports = {}

for candidate in ["candidate_004", "candidate_012"]:

    paths = sorted(
        root.glob(
            f"{candidate}_run_*/recovery_report.json"
        )
    )

    reports[candidate] = [
        json.loads(path.read_text())
        for path in paths
    ]

    if len(reports[candidate]) < 3:

        raise RuntimeError(
            f"Insufficient trials for {candidate}"
        )


metrics = {
    "Healthy success %":
        lambda r: r["summaries"]["healthy"]["success_rate"],

    "Healthy goodput":
        lambda r: r["summaries"]["healthy"]["goodput"],

    "Outage amplification":
        lambda r: r["summaries"]["outage"]["amplification"],

    "Recovery success %":
        lambda r: r["summaries"]["recovery"]["success_rate"],

    "Recovery goodput":
        lambda r: r["summaries"]["recovery"]["goodput"],

    "Recovery failed requests":
        lambda r: (
            r["summaries"]["recovery"]["requests"]
            - r["summaries"]["recovery"]["successful"]
        ),

    "Recovery time (s)":
        lambda r: r["recovery_time_seconds"],

    "Confirmation time (s)":
        lambda r: r.get("confirmation_time_seconds")
}


summary = {}

for name, extract in metrics.items():

    cells = []

    summary[name] = {}

    for candidate, trials in reports.items():

        values = [extract(trial) for trial in trials]

        observed = [
            value for value in values
            if value is not None
        ]

        if not observed:

            cells.append("Not observed")
            summary[name][candidate] = None
            continue

        mean = statistics.mean(observed)

        stddev = (
            statistics.stdev(observed)
            if len(observed) > 1
            else 0
        )

        summary[name][candidate] = {
            "mean": mean,
            "stddev": stddev,
            "min": min(observed),
            "max": max(observed),
            "samples": len(observed)
        }

        cells.append(
            f"{mean:.3f} +/- {stddev:.3f}"
            f" (n={len(observed)})"
        )

    table.add_row(name, *cells)


counts = []

for candidate, trials in reports.items():

    recovered = sum(
        trial["automatic_recovery"]
        for trial in trials
    )

    counts.append(
        f"{recovered}/{len(trials)}"
    )

table.add_row("Automatic recovery", *counts)

console.print(table)

output = root / "comparison.json"

output.write_text(
    json.dumps(
        {
            "metrics": summary,
            "automatic_recovery": {
                candidate: {
                    "confirmed": sum(
                        r["automatic_recovery"]
                        for r in trials
                    ),
                    "trials": len(trials)
                }
                for candidate, trials in reports.items()
            }
        },
        indent=4,
        allow_nan=False
    )
)

print("Saved:", output)
