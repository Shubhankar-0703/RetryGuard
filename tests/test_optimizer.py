import pytest

from retryguard.config import load_config
from retryguard.graph import build_graph
from retryguard.resilience.optimizer import (
    cap_retries,
    compare_policies,
    evaluate_retry_limits
)


@pytest.fixture
def graph():

    return build_graph(
        load_config("configs/services.yaml")
    )


def test_retry_cap(graph):

    proposed = cap_retries(graph, 1)

    assert all(
        data["retries"] <= 1
        for _, _, data in proposed.edges(data=True)
    )


def test_original_graph_unchanged(graph):

    cap_retries(graph, 0)

    assert all(
        data["retries"] == 2
        for _, _, data in graph.edges(data=True)
    )


def test_max_attempts_updated(graph):

    proposed = cap_retries(graph, 1)

    assert all(
        data["max_attempts"] == 2
        for _, _, data in proposed.edges(data=True)
    )


def test_zero_retry_amplification(graph):

    result = compare_policies(
        graph, "gateway", max_retries=0
    )

    assert result["after_attempts"] == 700
    assert result["after_amplification"] == 7


def test_one_retry_amplification(graph):

    result = compare_policies(
        graph, "gateway", max_retries=1
    )

    assert result["after_attempts"] == 3500
    assert result["after_amplification"] == 35


def test_original_amplification(graph):

    result = compare_policies(
        graph, "gateway", max_retries=2
    )

    assert result["after_attempts"] == 10300
    assert result["reduction_percent"] == 0


def test_avoided_attempts(graph):

    result = compare_policies(
        graph, "gateway", max_retries=1
    )

    assert result["avoided_attempts"] == 6800


def test_reduction_percentage(graph):

    result = compare_policies(
        graph, "gateway", max_retries=1
    )

    assert result["reduction_percent"] == 66.02


def test_policy_changes(graph):

    result = compare_policies(
        graph, "gateway", max_retries=1
    )

    assert len(result["changes"]) == 6


def test_evaluate_all_limits(graph):

    results = evaluate_retry_limits(
        graph, "gateway"
    )

    assert len(results) == 3

    assert [
        item["after_amplification"]
        for item in results
    ] == [7, 35, 103]


def test_invalid_retry_cap(graph):

    with pytest.raises(ValueError):

        cap_retries(graph, -1)


def test_cap_never_increases_retries(graph):

    proposed = cap_retries(graph, 10)

    assert all(
        data["retries"] == 2
        for _, _, data in proposed.edges(data=True)
    )
