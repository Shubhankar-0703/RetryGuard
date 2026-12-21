from dataclasses import asdict

import pytest

from retryguard.optimization.search_space import SearchSpace
from retryguard.optimization.evaluator import evaluate_screening


def valid_summaries():

    return {
        "failure_50": {
            "success_rate": {"mean": 100},
            "amplification": {"mean": 9.38},
            "p95_ms": {"mean": 102.03}
        },
        "failure_100": {
            "amplification": {"mean": 2.26}
        }
    }


def test_default_search_size():

    assert SearchSpace().size == 16


def test_candidate_count():

    candidates = list(SearchSpace().generate())

    assert len(candidates) == 16


def test_unique_candidate_ids():

    candidates = list(SearchSpace().generate())

    ids = [c.candidate_id for c in candidates]

    assert len(ids) == len(set(ids))


def test_unique_settings():

    candidates = list(SearchSpace().generate())

    settings = [
        tuple(sorted(asdict(c.settings).items()))
        for c in candidates
    ]

    assert len(settings) == len(set(settings))


def test_all_candidates_protected():

    for candidate in SearchSpace().generate():

        assert candidate.settings.mode == "protected"


def test_fixed_deadline():

    for candidate in SearchSpace().generate():

        assert candidate.settings.deadline_ms == 1900


def test_configuration_f_present():

    candidates = list(SearchSpace().generate())

    candidate = candidates[11]

    assert candidate.candidate_id == "candidate_012"

    s = candidate.settings

    assert s.failure_threshold == 20
    assert s.recovery_timeout == 0.5
    assert s.retry_ratio == 1.0
    assert s.base_delay_ms == 25


def test_custom_search_space():

    space = SearchSpace(
        failure_thresholds=(10,),
        recovery_timeouts=(0.5,),
        retry_ratios=(1.0,),
        base_delays_ms=(25,)
    )

    assert space.size == 1
    assert len(list(space.generate())) == 1


def test_empty_dimension_rejected():

    with pytest.raises(ValueError):

        SearchSpace(failure_thresholds=())


def test_duplicate_values_rejected():

    with pytest.raises(ValueError):

        SearchSpace(failure_thresholds=(20, 20))


def test_invalid_settings_rejected():

    space = SearchSpace(
        failure_thresholds=(-1,)
    )

    with pytest.raises(ValueError):

        list(space.generate())


def test_feasible_candidate():

    result = evaluate_screening(valid_summaries())

    assert result["feasible"] is True
    assert result["passed"] == 4
    assert result["total"] == 4


def test_low_availability_rejected():

    data = valid_summaries()

    data["failure_50"]["success_rate"]["mean"] = 90

    result = evaluate_screening(data)

    assert result["feasible"] is False
    assert result["passed"] == 3


def test_excessive_amplification_rejected():

    data = valid_summaries()

    data["failure_100"]["amplification"]["mean"] = 85

    assert evaluate_screening(data)["feasible"] is False


def test_excessive_latency_rejected():

    data = valid_summaries()

    data["failure_50"]["p95_ms"]["mean"] = 501

    assert evaluate_screening(data)["feasible"] is False


def test_boundary_values_accepted():

    data = valid_summaries()

    data["failure_50"]["success_rate"]["mean"] = 95
    data["failure_50"]["amplification"]["mean"] = 10
    data["failure_50"]["p95_ms"]["mean"] = 500
    data["failure_100"]["amplification"]["mean"] = 5

    assert evaluate_screening(data)["feasible"] is True


def test_missing_scenario_rejected():

    data = valid_summaries()

    del data["failure_100"]

    with pytest.raises(ValueError):

        evaluate_screening(data)


def test_nonfinite_metric_rejected():

    data = valid_summaries()

    data["failure_50"]["p95_ms"]["mean"] = float("nan")

    with pytest.raises(ValueError):

        evaluate_screening(data)
