import math


SCREENING_CRITERIA = {

    "failure_50": (
        ("success_rate", ">=", 95),
        ("amplification", "<=", 10),
        ("p95_ms", "<=", 500)
    ),

    "failure_100": (
        ("amplification", "<=", 5),
    )
}


def evaluate_screening(summaries):

    checks = []

    for scenario, criteria in SCREENING_CRITERIA.items():

        if scenario not in summaries:

            raise ValueError(
                f"Missing scenario: {scenario}"
            )

        for metric, operator, target in criteria:

            actual = summaries[scenario][metric]["mean"]

            if not math.isfinite(actual):

                raise ValueError(
                    f"Invalid metric: {scenario}/{metric}"
                )

            if operator == ">=":

                passed = actual >= target

            else:

                passed = actual <= target

            checks.append({
                "scenario": scenario,
                "metric": metric,
                "operator": operator,
                "target": target,
                "actual": actual,
                "passed": passed
            })

    passed_count = sum(
        check["passed"]
        for check in checks
    )

    return {
        "feasible": all(
            check["passed"]
            for check in checks
        ),
        "passed": passed_count,
        "total": len(checks),
        "checks": checks
    }
