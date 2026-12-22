"""Generate benchmark documentation from recorded Docker experiments."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

DATA = ROOT / "experiments/docker/comparative"
OUTPUT = ROOT / "docs/benchmarks.md"

SCENARIOS = {
    "healthy": "Healthy",
    "failure_10": "10% database failure",
    "failure_50": "50% database failure",
    "failure_100": "Complete database outage",
    "slow_database": "Slow database",
}

METRICS = {
    "success_rate": "Success rate (%)",
    "throughput": "Completion throughput (req/s)",
    "p95_ms": "P95 latency (ms)",
    "p99_ms": "P99 latency (ms)",
    "amplification": "Invocation amplification",
    "total_invocations": "Total invocations",
    "total_retries": "Total retries",
    "database_invocations": "Database invocations",
    "bank_api_invocations": "Bank API invocations",
}


def load_summary(mode):
    path = DATA / mode / "all_summary.json"

    with path.open() as file:
        data = json.load(file)

    for scenario in SCENARIOS:
        if scenario not in data:
            raise ValueError(f"Missing scenario: {mode}/{scenario}")

        for metric in METRICS:
            entry = data[scenario][metric]

            if entry["samples"] != 3:
                raise ValueError(f"Unexpected sample count: {mode}/{scenario}/{metric}")

    return data


def mean(data, scenario, metric):
    return data[scenario][metric]["mean"]


def reduction(before, after):
    if before == 0:
        return None

    return (before - after) / before * 100


def comparison_table(baseline, protected, metric):
    lines = [
        "| Scenario | Baseline | Protected | Change (%) |",
        "|---|---:|---:|---:|",
    ]

    for scenario, label in SCENARIOS.items():
        before = mean(baseline, scenario, metric)
        after = mean(protected, scenario, metric)

        change = (after - before) / before * 100 if before else None

        change_text = f"{change:+.2f}%" if change is not None else "N/A"

        lines.append(f"| {label} | {before:,.2f} | {after:,.2f} | {change_text} |")

    return "\n".join(lines)


def main():
    baseline = load_summary("baseline")
    protected = load_summary("protected")

    lines = [
        "# RetryGuard — Experimental Benchmark Report",
        "",
        "## 1. Executive Summary",
        "",
        "This report compares baseline and protected execution",
        "using recorded Docker benchmark experiments.",
        "",
        "| Measurement | Baseline | Protected | Relative change |",
        "|---|---:|---:|---:|",
    ]

    highlights = [
        (
            "50% failure amplification",
            "failure_50",
            "amplification",
        ),
        (
            "50% failure P95 latency (ms)",
            "failure_50",
            "p95_ms",
        ),
        (
            "50% failure completion throughput (req/s)",
            "failure_50",
            "throughput",
        ),
        (
            "Complete outage amplification",
            "failure_100",
            "amplification",
        ),
        (
            "Complete outage retries",
            "failure_100",
            "total_retries",
        ),
        (
            "Complete outage database invocations",
            "failure_100",
            "database_invocations",
        ),
        (
            "Slow database P95 time-to-fail (ms)",
            "slow_database",
            "p95_ms",
        ),
    ]

    for label, scenario, metric in highlights:
        before = mean(baseline, scenario, metric)
        after = mean(protected, scenario, metric)
        change = reduction(before, after)

        change_text = "N/A" if change is None else f"{-change:+.0f}%"

        lines.append(f"| {label} | {before:,.2f} | {after:,.2f} | {change_text} |")

    lines.extend(
        [
            "",
            "Both modes achieved 100% observed success in healthy",
            "and partial-failure scenarios.",
            "",
            "Protected execution incurred higher latency and lower",
            "completion throughput during partial failures.",
            "",
            "Both modes recorded zero successful root requests",
            "during complete outage and slow database scenarios.",
            "",
            "Executive summary changes are rounded descriptive",
            "estimates based on three trials per experimental cell.",
            "They are not confidence intervals or universal guarantees.",
            "",
            "Reduced amplification demonstrates failure containment,",
            "not restored end-to-end availability.",
            "",
            "The baseline uses immediate retries without the combined",
            "protected-mode mechanisms. It is a simple reference policy,",
            "not a representative comparison against all production",
            "retry implementations.",
            "",
            "## 2. Experimental Methodology",
            "",
            "| Parameter | Value |",
            "|---|---|",
            "| Runtime | Docker Compose |",
            "| Services | 6 |",
            "| Execution modes | Baseline and protected |",
            "| Scenarios | 5 |",
            "| Trials per scenario per mode | 3 |",
            "| Requests per trial | 100 |",
            "| Concurrency | 10 |",
            "| Total trials | 30 |",
            "| Total root requests | 3000 |",
            "| Workload model | Closed-loop |",
            "",
            "The workload parameters above describe the recorded",
            "comparative experiment design.",
            "",
            "### Failure Scenarios",
            "",
            "| Scenario | Failure probability | Injected latency |",
            "|---|---:|---:|",
            "| Healthy | 0% | 0 ms |",
            "| Failure 10 | 10% | 0 ms |",
            "| Failure 50 | 50% | 0 ms |",
            "| Failure 100 | 100% | 0 ms |",
            "| Slow database | 0% | 1200 ms |",
            "",
            "Failures and latency are injected into the database.",
            "",
            "## 3. Metric Definitions",
            "",
            "- Success rate: successful root requests divided by",
            "  submitted root requests.",
            "- Completion throughput: completed root requests",
            "  per second, including failed requests.",
            "- Goodput: successful root requests per second.",
            "- Amplification: observed service invocations divided",
            "  by submitted root requests.",
            "- P95 and P99: per-trial latency percentiles.",
            "",
            "Reported means of trial percentiles are not pooled",
            "percentiles calculated across all individual requests.",
            "",
            "## 4. Comparative Results",
            "",
            "All values below are means across three trials.",
            "Positive change indicates an increase in the metric;",
            "negative change indicates a decrease.",
        ]
    )

    for index, (metric, label) in enumerate(METRICS.items(), 1):
        lines.extend(
            [
                "",
                f"### 4.{index} {label}",
                "",
                comparison_table(baseline, protected, metric),
            ]
        )

    lines.extend(
        [
            "",
            "## 5. Protected-Mode Variability",
            "",
            "| Scenario | Metric | Mean | Std. dev. | Min | Max |",
            "|---|---|---:|---:|---:|---:|",
        ]
    )

    for scenario, label in SCENARIOS.items():
        for metric in ("amplification", "p95_ms", "throughput"):
            entry = protected[scenario][metric]

            lines.append(
                f"| {label} | {metric} | "
                f"{entry['mean']:.2f} | "
                f"{entry['stddev']:.2f} | "
                f"{entry['min']:.2f} | "
                f"{entry['max']:.2f} |"
            )

    lines.extend(
        [
            "",
            "Observed ranges are not confidence intervals.",
            "",
            "## 6. Resilience Mechanism Observability",
            "",
            "| Scenario | Circuit rejections | Budget rejections |",
            "|---|---:|---:|",
        ]
    )

    for scenario, label in SCENARIOS.items():
        circuit = mean(protected, scenario, "circuit_rejections")
        budget = mean(protected, scenario, "budget_rejections")

        lines.append(f"| {label} | {circuit:.2f} | {budget:.2f} |")

    lines.extend(
        [
            "",
            "## 7. Benchmark Visualizations",
        ]
    )

    charts = {
        "amplification": "Invocation Amplification",
        "p95_ms": "P95 Latency",
        "p99_ms": "P99 Latency",
        "total_retries": "Retry Volume",
        "success_rate": "Success Rate",
        "throughput": "Completion Throughput",
        "database_invocations": "Database Invocations",
        "bank_api_invocations": "Bank API Invocations",
    }

    for filename, title in charts.items():
        relative = f"assets/benchmarks/docker/{filename}.png"

        if not (ROOT / relative).is_file():
            raise FileNotFoundError(relative)

        lines.extend(
            [
                "",
                f"### {title}",
                "",
                f"![{title}](../{relative})",
            ]
        )

    lines.extend(
        [
            "",
            "## 8. Experimental Findings",
            "",
            "### Healthy and Partial-Failure Behavior",
            "",
            "The recommended policy preserved observed success",
            "rates in healthy and partial-failure scenarios.",
            "",
            "Partial failures incurred additional latency and",
            "lower completion throughput in protected mode.",
            "",
            "### Severe Failure Containment",
            "",
            "Protected execution reduced invocation amplification",
            "and retry volume during complete database failure.",
            "",
            "### Slow Dependency Containment",
            "",
            "Protected execution reduced P95 time-to-fail and",
            "invocation amplification during slow database trials.",
            "",
            "Neither mode successfully completed root requests.",
            "The protected request deadline is 1900 ms.",
            "The observed time-to-fail is consistent with deadline",
            "enforcement, but its independent contribution has not",
            "been isolated experimentally.",
            "",
            "This is not an improvement in successful request latency.",
            "",
            "### Retry Budget Interpretation",
            "",
            "No retry budget rejections were observed in these",
            "comparative Docker experiments.",
            "",
            "The results do not independently establish the",
            "retry budget's contribution to failure containment.",
            "",
            "## 9. Limitations",
            "",
            "- Three trials per scenario and execution mode.",
            "- Local containerized experimental environment.",
            "- Closed-loop workload rather than open-loop arrivals.",
            "- No claim of production-scale performance.",
            "- No comprehensive mechanism ablation study.",
            "- No formal confidence intervals for comparative effects.",
            "- Immediate retries provide a simple reference baseline.",
            "- Policy selection and validation used the same laboratory.",
            "- No independent held-out topology validation.",
            "- Individual mechanism contributions remain unestablished.",
            "- Random failure realizations may differ across trials.",
            "- Complete outages remain unavailable.",
            "- Faster failed requests do not imply improved goodput.",
            "",
            "## 10. Experimental Evidence",
            "",
            "- [Baseline summary](../experiments/docker/comparative/baseline/all_summary.json)",
            "- [Protected summary](../experiments/docker/comparative/protected/all_summary.json)",
            "- [Recommended policy](../configs/policies/recommended.yaml)",
            "- [System architecture](architecture.md)",
            "- [Resilience design](resilience-design.md)",
            "",
            "## 11. Regenerate This Report",
            "",
            "From the repository root:",
            "",
            "```bash",
            "python scripts/generate_benchmark_docs.py",
            "```",
            "",
            "The generator reads existing experimental evidence.",
            "It does not rerun experiments or modify raw results.",
        ]
    )

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text("\n".join(lines) + "\n", encoding="utf-8")

    display_path = OUTPUT.relative_to(ROOT) if OUTPUT.is_relative_to(ROOT) else OUTPUT

    print(f"Generated: {display_path}")
    print(f"Lines: {len(lines)}")
    print(f"Scenarios: {len(SCENARIOS)}")
    print(f"Comparative metrics: {len(METRICS)}")
    print(f"Charts: {len(charts)}")
    print("BENCHMARK REPORT GENERATED SUCCESSFULLY")


if __name__ == "__main__":
    main()
