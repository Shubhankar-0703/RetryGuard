import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


ROOT = Path("experiments/docker")
OUTPUT = Path("assets/benchmarks/docker")

OUTPUT.mkdir(parents=True, exist_ok=True)

data = json.loads(
    (ROOT / "comparison.json").read_text()
)["comparison"]

scenarios = list(data)

labels = [
    "Healthy",
    "10% Failure",
    "50% Failure",
    "Outage",
    "Slow DB",
]

metrics = {
    "success_rate": "Success Rate (%)",
    "throughput": "Throughput (requests/sec)",
    "p95_ms": "P95 Latency (ms)",
    "p99_ms": "P99 Latency (ms)",
    "amplification": "Request Amplification",
    "total_retries": "Total Retries",
    "database_invocations": "Database Invocations",
    "bank_api_invocations": "Bank API Invocations",
}

for metric, ylabel in metrics.items():

    baseline = [
        data[s][metric]["baseline"]
        for s in scenarios
    ]

    protected = [
        data[s][metric]["protected"]
        for s in scenarios
    ]

    x = np.arange(len(scenarios))
    width = 0.36

    fig, ax = plt.subplots(figsize=(11, 6))

    bars1 = ax.bar(
        x - width / 2,
        baseline,
        width,
        label="Baseline",
        color="#dc2626",
    )

    bars2 = ax.bar(
        x + width / 2,
        protected,
        width,
        label="Protected",
        color="#16a34a",
    )

    ax.set_title(
        f"RetryGuard Docker: {ylabel}",
        fontweight="bold",
    )

    ax.set_ylabel(ylabel)
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.legend()
    ax.grid(axis="y", alpha=0.2)
    ax.margins(y=0.15)

    ax.bar_label(
        bars1,
        fmt="%.2f",
        padding=3,
        fontsize=8,
    )

    ax.bar_label(
        bars2,
        fmt="%.2f",
        padding=3,
        fontsize=8,
    )

    fig.tight_layout()

    path = OUTPUT / f"{metric}.png"

    fig.savefig(path, dpi=200)
    plt.close(fig)

    print(f"Saved: {path}")
