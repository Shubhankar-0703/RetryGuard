import pytest

from retryguard.optimization.validation import (
    FULL_CRITERIA,
    meets_target,
    evaluate_full_policy
)


def valid_summaries():

    summaries = {}

    for scenario, criteria in FULL_CRITERIA.items():

        summaries[scenario] = {}

        for metric, operator, target in criteria:

            summaries[scenario][metric] = {
                "mean": target,
                "min": target,
                "max": target,
                "stddev": 0.0
            }

    return summaries


@pytest.mark.parametrize(
    "actual,operator,target,expected",
    [
        (100, ">=", 95, True),
        (95, ">=", 95, True),
        (90, ">=", 95, False),
        (9, "<=", 10, True),
        (10, "<=", 10, True),
        (11, "<=", 10, False)
    ]
)
def test_target_comparison(
    actual, operator, target, expected
):

    assert meets_target(
        actual, operator, target
    ) == expected


def test_all_criteria_pass():

    result = evaluate_full_policy(
        valid_summaries()
    )

    assert result["total"] == 7
    assert result["mean_passed"] == 7
    assert result["worst_passed"] == 7
    assert result["mean_feasible"]
    assert result["strict_feasible"]


def test_mean_pass_worst_fail():

    data = valid_summaries()

    data["failure_50"]["success_rate"] = {
        "mean": 96,
        "min": 80,
        "max": 100,
        "stddev": 8.94
    }

    result = evaluate_full_policy(data)

    assert result["mean_feasible"]
    assert not result["strict_feasible"]
    assert result["worst_passed"] == 6


def test_amplification_worst_case():

    data = valid_summaries()

    data["failure_100"]["amplification"] = {
        "mean": 4,
        "min": 2,
        "max": 6,
        "stddev": 2
    }

    result = evaluate_full_policy(data)

    assert result["mean_feasible"]
    assert not result["strict_feasible"]


def test_mean_failure():

    data = valid_summaries()

    data["slow_database"]["p95_ms"] = {
        "mean": 2100,
        "min": 2000,
        "max": 2200,
        "stddev": 100
    }

    result = evaluate_full_policy(data)

    assert not result["mean_feasible"]
    assert not result["strict_feasible"]


def test_missing_scenario():

    data = valid_summaries()

    del data["healthy"]

    with pytest.raises(ValueError):
        evaluate_full_policy(data)


def test_nonfinite_metric():

    with pytest.raises(ValueError):
        meets_target(float("nan"), ">=", 95)


def test_invalid_operator():

    with pytest.raises(ValueError):
        meets_target(100, "==", 100)
