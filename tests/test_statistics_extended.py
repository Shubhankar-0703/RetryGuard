import pytest

from retryguard.lab.statistics import (
    compare_summaries,
    extract_metrics,
    percentage_reduction,
    summarize_trials,
    summarize_values,
)


def make_trial(success_rate=100.0, invocations=700):
    return {
        "performance": {
            "success_rate": success_rate,
            "throughput": 100.0,
            "average_latency_ms": 20.0,
            "p50_ms": 15.0,
            "p95_ms": 40.0,
            "p99_ms": 60.0,
        },
        "metrics": {
            "total_invocations": invocations,
            "total_retries": 10,
            "services": {
                "database": {
                    "received_requests": 200,
                },
                "bank_api": {
                    "received_requests": 100,
                },
            },
        },
        "resilience": {
            "total_circuit_rejections": 5,
            "total_budget_rejections": 2,
        },
        "observed_amplification": invocations / 100,
    }


def test_extract_metrics():
    result = extract_metrics(make_trial())

    assert result == {
        "success_rate": 100.0,
        "throughput": 100.0,
        "average_latency_ms": 20.0,
        "p50_ms": 15.0,
        "p95_ms": 40.0,
        "p99_ms": 60.0,
        "total_invocations": 700,
        "total_retries": 10,
        "amplification": 7.0,
        "circuit_rejections": 5,
        "budget_rejections": 2,
        "database_invocations": 200,
        "bank_api_invocations": 100,
    }


def test_summarize_multiple_trials():
    results = [
        make_trial(100, 700),
        make_trial(98, 800),
        make_trial(96, 900),
    ]

    summary = summarize_trials(results)

    assert summary["success_rate"]["mean"] == 98
    assert summary["success_rate"]["min"] == 96
    assert summary["success_rate"]["max"] == 100
    assert summary["success_rate"]["stddev"] == 2
    assert summary["success_rate"]["samples"] == 3

    assert summary["amplification"]["mean"] == 8
    assert summary["total_invocations"]["mean"] == 800


def test_summarize_single_trial():
    summary = summarize_trials([make_trial()])

    assert summary["success_rate"]["samples"] == 1
    assert summary["success_rate"]["stddev"] == 0


def test_summarize_empty_trials():
    with pytest.raises(ValueError, match="No trial results"):
        summarize_trials([])


def test_summarize_empty_values():
    with pytest.raises(ValueError, match="No observations"):
        summarize_values([])


@pytest.mark.parametrize(
    ("baseline", "protected", "expected"),
    [
        (100, 50, 50.0),
        (100, 100, 0.0),
        (100, 150, -50.0),
        (100, 0, 100.0),
        (0, 10, None),
        (0, 0, None),
        (85, 2, 97.6471),
    ],
)
def test_percentage_reduction(baseline, protected, expected):
    assert percentage_reduction(baseline, protected) == expected


def test_compare_summaries():
    baseline = {
        "amplification": {"mean": 85},
        "p95_ms": {"mean": 6000},
    }

    protected = {
        "amplification": {"mean": 2},
        "p95_ms": {"mean": 1900},
    }

    comparison = compare_summaries(baseline, protected)

    assert comparison["amplification"] == {
        "baseline": 85,
        "protected": 2,
        "reduction_percent": 97.6471,
    }

    assert comparison["p95_ms"]["reduction_percent"] == 68.3333


def test_compare_summaries_missing_metric():
    baseline = {
        "amplification": {"mean": 85},
        "baseline_only": {"mean": 10},
    }

    protected = {
        "amplification": {"mean": 2},
        "protected_only": {"mean": 20},
    }

    comparison = compare_summaries(baseline, protected)

    assert set(comparison) == {"amplification"}


def test_compare_empty_summaries():
    assert compare_summaries({}, {}) == {}
