import networkx as nx
import pytest

from retryguard.config import load_config
from retryguard.graph import build_graph
from retryguard.resilience.recommender import (
    generate_recommendations,
    SEVERITY_ORDER
)


@pytest.fixture
def graph():

    return build_graph(
        load_config("configs/services.yaml")
    )


@pytest.fixture
def recommendations(graph):

    return generate_recommendations(
        graph,
        "gateway"
    )


def test_recommendations_generated(recommendations):

    assert len(recommendations) > 0


def test_database_high_amplification(recommendations):

    assert any(
        item.rule == "HIGH_AMPLIFICATION"
        and item.target == "database"
        for item in recommendations
    )


def test_bank_high_amplification(recommendations):

    assert any(
        item.rule == "HIGH_AMPLIFICATION"
        and item.target == "bank_api"
        for item in recommendations
    )


def test_retry_stacking(recommendations):

    assert any(
        item.rule == "RETRY_STACKING"
        for item in recommendations
    )


def test_timeout_mismatch(recommendations):

    assert any(
        item.rule == "TIMEOUT_MISMATCH"
        for item in recommendations
    )


def test_multiple_paths(recommendations):

    item = next(
        item for item in recommendations
        if item.rule == "MULTIPLE_PATHS"
        and item.target == "database"
    )

    assert item.evidence["dependency_paths"] == 2


def test_critical_database(recommendations):

    assert any(
        item.rule == "CRITICAL_DEPENDENCY"
        and item.target == "database"
        for item in recommendations
    )


def test_excessive_retries(recommendations):

    assert any(
        item.rule == "EXCESSIVE_RETRIES"
        for item in recommendations
    )


def test_severity_order(recommendations):

    levels = [
        SEVERITY_ORDER[item.severity]
        for item in recommendations
    ]

    assert levels == sorted(levels)


def test_serialization(recommendations):

    result = recommendations[0].to_dict()

    assert "rule" in result
    assert "evidence" in result
    assert "action" in result


def test_unknown_entrypoint(graph):

    with pytest.raises(ValueError):

        generate_recommendations(graph, "unknown")


def test_cycle_rejected(graph):

    graph.add_edge("database", "gateway")

    with pytest.raises(ValueError):

        generate_recommendations(graph, "gateway")


def test_unreachable_service_ignored(graph):

    graph.add_node("unreachable")

    results = generate_recommendations(
        graph,
        "gateway"
    )

    assert all(
        "unreachable" not in item.target
        for item in results
    )


def test_single_service():

    graph = nx.DiGraph()
    graph.add_node("gateway")

    results = generate_recommendations(
        graph,
        "gateway"
    )

    assert not any(
        item.rule == "HIGH_AMPLIFICATION"
        for item in results
    )


def test_invalid_amplification_threshold(graph):

    with pytest.raises(ValueError):

        generate_recommendations(
            graph,
            "gateway",
            amplification_threshold=0
        )


def test_invalid_blast_radius_threshold(graph):

    with pytest.raises(ValueError):

        generate_recommendations(
            graph,
            "gateway",
            blast_radius_threshold=101
        )
