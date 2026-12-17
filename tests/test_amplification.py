import pytest
import networkx as nx

from retryguard.config import load_config
from retryguard.graph import build_graph
from retryguard.amplification import calculate_amplification


@pytest.fixture
def graph():
    return build_graph(
        load_config("configs/services.yaml")
    )


def get_service(result, name):
    return next(
        item for item in result["service_results"]
        if item["service"] == name
    )


def test_database_amplification(graph):
    result = calculate_amplification(graph, "gateway", 100)
    database = get_service(result, "database")

    assert database["attempts"] == 5400
    assert database["amplification"] == 54


def test_bank_amplification(graph):
    result = calculate_amplification(graph, "gateway", 100)

    assert get_service(result, "bank_api")["attempts"] == 2700


def test_total_attempts(graph):
    result = calculate_amplification(graph, "gateway", 100)

    assert result["total_attempts"] == 10300


def test_baseline(graph):
    result = calculate_amplification(graph, "gateway", 100)

    assert result["total_baseline"] == 700


def test_retry_overhead(graph):
    result = calculate_amplification(graph, "gateway", 100)

    assert result["total_retry_overhead"] == 9600


def test_zero_retries(graph):

    for source, target in graph.edges():
        graph[source][target]["retries"] = 0

    result = calculate_amplification(graph, "gateway", 100)

    assert result["total_attempts"] == 700
    assert result["total_retry_overhead"] == 0
    assert result["retry_multiplier"] == 1


def test_single_request(graph):
    result = calculate_amplification(graph, "gateway", 1)

    assert result["total_attempts"] == 103


def test_invalid_requests(graph):

    for requests in [0, -1, 1.5, True]:

        with pytest.raises(ValueError):
            calculate_amplification(
                graph, "gateway", requests
            )


def test_invalid_entrypoint(graph):

    with pytest.raises(ValueError):
        calculate_amplification(graph, "unknown", 100)


def test_cycle_rejection():

    graph = nx.DiGraph()

    graph.add_edge("A", "B", retries=2)
    graph.add_edge("B", "A", retries=2)

    with pytest.raises(ValueError):
        calculate_amplification(graph, "A", 100)


def test_disconnected_service(graph):

    graph.add_node("notifications")

    result = calculate_amplification(graph, "gateway", 100)

    assert get_service(result, "notifications")["attempts"] == 0


def test_different_retry_policies():

    graph = nx.DiGraph()

    graph.add_edge("A", "B", retries=1)
    graph.add_edge("B", "C", retries=3)

    result = calculate_amplification(graph, "A", 100)

    assert get_service(result, "B")["attempts"] == 200
    assert get_service(result, "C")["attempts"] == 800


def test_fan_in():

    graph = nx.DiGraph()

    graph.add_edge("A", "B", retries=1)
    graph.add_edge("A", "C", retries=2)
    graph.add_edge("B", "D", retries=1)
    graph.add_edge("C", "D", retries=3)

    result = calculate_amplification(graph, "A", 100)

    assert get_service(result, "D")["attempts"] == 1600


def test_single_service():

    graph = nx.DiGraph()
    graph.add_node("gateway")

    result = calculate_amplification(graph, "gateway", 100)

    assert result["total_attempts"] == 100
    assert result["system_amplification"] == 1
