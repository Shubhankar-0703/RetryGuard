import pytest
import networkx as nx

from retryguard.config import load_config
from retryguard.graph import (
    build_graph,
    get_all_paths,
    get_execution_order
)
from retryguard.analyzer import (
    analyze_failure,
    rank_critical_services
)


@pytest.fixture
def graph():
    config = load_config("configs/services.yaml")
    return build_graph(config)


def test_node_count(graph):
    assert graph.number_of_nodes() == 6


def test_edge_count(graph):
    assert graph.number_of_edges() == 6


def test_directed_graph(graph):
    assert graph.is_directed()


def test_acyclic_graph(graph):
    assert nx.is_directed_acyclic_graph(graph)


def test_retry_attributes(graph):
    assert graph["gateway"]["orders"]["retries"] == 2
    assert graph["gateway"]["orders"]["max_attempts"] == 3


def test_database_failure(graph):
    result = analyze_failure(graph, "database")
    assert result["affected_count"] == 5
    assert result["blast_radius"] == 83.33


def test_gateway_failure(graph):
    result = analyze_failure(graph, "gateway")
    assert result["affected_count"] == 1


def test_bank_failure(graph):
    result = analyze_failure(graph, "bank_api")
    assert result["affected_count"] == 4


def test_database_paths(graph):
    paths = get_all_paths(graph, "gateway", "database")
    assert len(paths) == 2


def test_critical_service(graph):
    ranking = rank_critical_services(graph)
    assert ranking[0]["failed_service"] == "database"


def test_topological_order(graph):
    order = get_execution_order(graph)
    assert order[0] == "gateway"

    for source, target in graph.edges():
        assert order.index(source) < order.index(target)


def test_unknown_service(graph):
    with pytest.raises(ValueError):
        analyze_failure(graph, "unknown")


def test_cycle_detection():
    config = load_config("configs/services.yaml")

    config["services"]["database"]["dependencies"].append({
        "service": "gateway",
        "retries": 1
    })

    with pytest.raises(ValueError, match="Circular dependency"):
        build_graph(config)


def test_invalid_retries():
    config = load_config("configs/services.yaml")

    config["services"]["gateway"]["dependencies"][0]["retries"] = -1

    with pytest.raises(ValueError, match="Invalid retry count"):
        build_graph(config)


def test_unknown_dependency():
    config = load_config("configs/services.yaml")

    config["services"]["gateway"]["dependencies"].append({
        "service": "unknown",
        "retries": 1
    })

    with pytest.raises(ValueError, match="Unknown dependency"):
        build_graph(config)
