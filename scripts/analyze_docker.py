import json
from pathlib import Path

ROOT = Path("experiments/docker")
COMPARATIVE = ROOT / "comparative"

SCENARIOS = [
    "healthy",
    "failure_10",
    "failure_50",
    "failure_100",
    "slow_database",
]


def load_summary(mode):
    path = COMPARATIVE / mode / "all_summary.json"
    return json.loads(path.read_text())


def reduction(baseline, protected):
    if baseline == 0:
        return None

    return (baseline - protected) / baseline * 100


def main():
    baseline = load_summary("baseline")
    protected = load_summary("protected")

    metrics = [
        "success_rate",
        "throughput",
        "p95_ms",
        "p99_ms",
        "total_invocations",
        "total_retries",
        "amplification",
        "database_invocations",
        "bank_api_invocations",
    ]

    comparison = {}

    for scenario in SCENARIOS:
        comparison[scenario] = {}

        for metric in metrics:
            b = baseline[scenario][metric]["mean"]
            p = protected[scenario][metric]["mean"]

            comparison[scenario][metric] = {
                "baseline": b,
                "protected": p,
                "change": round(p - b, 4),
                "reduction_pct": reduction(b, p),
            }

    criteria = [
        ("healthy", "success_rate", ">=", 100),
        ("failure_10", "success_rate", ">=", 99),
        ("failure_50", "success_rate", ">=", 95),
        ("failure_50", "amplification", "<=", 10),
        ("failure_50", "p95_ms", "<=", 500),
        ("failure_100", "amplification", "<=", 5),
        ("slow_database", "p95_ms", "<=", 2000),
    ]

    validation = []

    for scenario, metric, operator, target in criteria:
        stats = protected[scenario][metric]

        mean = stats["mean"]

        if operator == ">=":
            worst = stats["min"]
            mean_pass = mean >= target
            strict_pass = worst >= target
        else:
            worst = stats["max"]
            mean_pass = mean <= target
            strict_pass = worst <= target

        validation.append(
            {
                "scenario": scenario,
                "metric": metric,
                "operator": operator,
                "target": target,
                "mean": mean,
                "worst": worst,
                "mean_pass": mean_pass,
                "strict_pass": strict_pass,
            }
        )

    mean_score = sum(item["mean_pass"] for item in validation)

    strict_score = sum(item["strict_pass"] for item in validation)

    result = {
        "comparison": comparison,
        "validation": validation,
        "mean_score": mean_score,
        "strict_score": strict_score,
        "total_criteria": len(criteria),
    }

    output = ROOT / "comparison.json"

    output.write_text(json.dumps(result, indent=2))

    lines = [
        "# RetryGuard Docker Benchmark Report",
        "",
        "## Experimental comparison",
        "",
        "| Scenario | Metric | Baseline | Protected |",
        "|---|---|---:|---:|",
    ]

    for scenario in SCENARIOS:
        for metric in metrics:
            values = comparison[scenario][metric]

            lines.append(
                f"| {scenario} | {metric} | "
                f"{values['baseline']:.4f} | "
                f"{values['protected']:.4f} |"
            )

    lines.extend(
        [
            "",
            "## Policy validation",
            "",
            "| Scenario | Metric | Target | Mean | Worst | Result |",
            "|---|---|---|---:|---:|---|",
        ]
    )

    for item in validation:
        status = "PASS" if item["strict_pass"] else "FAIL"

        lines.append(
            f"| {item['scenario']} | "
            f"{item['metric']} | "
            f"{item['operator']} {item['target']} | "
            f"{item['mean']:.4f} | "
            f"{item['worst']:.4f} | {status} |"
        )

    lines.extend(
        [
            "",
            f"Mean validation: {mean_score}/7",
            "",
            f"Strict validation: {strict_score}/7",
            "",
            "## Limitations",
            "",
            "- Local containerized experimental environment.",
            "- Three trials per scenario.",
            "- Randomized failure injection.",
            "- Throughput includes unsuccessful requests.",
            "- Results do not establish production guarantees.",
        ]
    )

    report = ROOT / "findings.md"

    report.write_text("\n".join(lines) + "\n")

    print(f"Mean validation: {mean_score}/7")
    print(f"Strict validation: {strict_score}/7")
    print(f"Comparison saved: {output}")
    print(f"Report saved: {report}")


if __name__ == "__main__":
    main()
