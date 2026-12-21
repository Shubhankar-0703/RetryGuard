import math


FULL_CRITERIA = {
    "healthy": (
        ("success_rate", ">=", 100),
    ),
    "failure_10": (
        ("success_rate", ">=", 99),
    ),
    "failure_50": (
        ("success_rate", ">=", 95),
        ("amplification", "<=", 10),
        ("p95_ms", "<=", 500),
    ),
    "failure_100": (
        ("amplification", "<=", 5),
    ),
    "slow_database": (
        ("p95_ms", "<=", 2000),
    )
}


def meets_target(actual, operator, target):

    if not math.isfinite(actual):
        raise ValueError("Non-finite metric")

    if operator == ">=":
        return actual >= target

    if operator == "<=":
        return actual <= target

    raise ValueError(f"Unknown operator: {operator}")


def evaluate_full_policy(summaries):

    checks = []

    for scenario, criteria in FULL_CRITERIA.items():

        if scenario not in summaries:
            raise ValueError(
                f"Missing scenario: {scenario}"
            )

        for metric, operator, target in criteria:

            statistics = summaries[scenario][metric]

            mean = statistics["mean"]

            worst = (
                statistics["min"]
                if operator == ">="
                else statistics["max"]
            )

            checks.append({
                "scenario": scenario,
                "metric": metric,
                "operator": operator,
                "target": target,
                "mean": mean,
                "worst": worst,
                "stddev": statistics["stddev"],
                "mean_passed": meets_target(
                    mean, operator, target
                ),
                "worst_passed": meets_target(
                    worst, operator, target
                )
            })

    mean_passed = sum(
        check["mean_passed"]
        for check in checks
    )

    worst_passed = sum(
        check["worst_passed"]
        for check in checks
    )

    return {
        "total": len(checks),
        "mean_passed": mean_passed,
        "worst_passed": worst_passed,
        "mean_feasible": mean_passed == len(checks),
        "strict_feasible": worst_passed == len(checks),
        "checks": checks
    }
