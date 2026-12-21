import json
from pathlib import Path

import matplotlib.pyplot as plt


ROOT = Path("experiments/comparative")
OUTPUT = Path("assets/benchmarks")

OUTPUT.mkdir(parents=True, exist_ok=True)

baseline = json.loads(
    (ROOT / "baseline/all_summary.json").read_text()
)

protected = json.loads(
    (ROOT / "protected/all_summary.json").read_text()
)

scenarios = list(baseline)

labels = [
    "Healthy",
    "10% Failure",
    "50% Failure",
    "100% Failure",
    "Slow DB"
]


def plot_metric(
    metric,
    title,
    ylabel,
    filename,
    log_scale=False
):

    before = [
        baseline[s][metric]["mean"]
        for s in scenarios
    ]

    after = [
        protected[s][metric]["mean"]
        for s in scenarios
    ]

    x = list(range(len(scenarios)))

    width = 0.36

    fig, ax = plt.subplots(figsize=(11, 6))

    bars1 = ax.bar(
        [i - width / 2 for i in x],
        before,
        width,
        label="Baseline",
        color="#64748b"
    )

    bars2 = ax.bar(
        [i + width / 2 for i in x],
        after,
        width,
        label="Protected",
        color="#2563eb"
    )

    ax.set_title(
        title,
        fontsize=16,
        fontweight="bold",
        pad=20
    )

    ax.set_ylabel(ylabel)
    ax.set_xticks(x, labels)
    ax.legend()
    ax.grid(axis="y", alpha=0.2)
    ax.set_axisbelow(True)

    if log_scale:
        ax.set_yscale("log")

    ax.bar_label(bars1, fmt="%.2f", padding=3)
    ax.bar_label(bars2, fmt="%.2f", padding=3)

    ax.margins(y=0.2)

    fig.tight_layout()

    fig.savefig(
        OUTPUT / filename,
        dpi=200,
        bbox_inches="tight"
    )

    plt.close(fig)


plot_metric(
    "amplification",
    "RetryGuard - Request Amplification",
    "Service invocations per gateway request",
    "amplification.png"
)

plot_metric(
    "success_rate",
    "RetryGuard - Request Success Rate",
    "Success rate (%)",
    "success_rate.png"
)

plot_metric(
    "p95_ms",
    "RetryGuard - P95 Latency",
    "Latency (milliseconds, log scale)",
    "latency.png",
    log_scale=True
)

plot_metric(
    "throughput",
    "RetryGuard - Request Throughput",
    "Completed requests per second",
    "throughput.png"
)

plot_metric(
    "total_retries",
    "RetryGuard - Retry Traffic",
    "Mean retries per trial",
    "retries.png"
)

print(f"Generated 5 benchmark charts in {OUTPUT}")
