import networkx as nx


def calculate_amplification(
    graph: nx.DiGraph,
    entrypoint: str,
    requests: int = 100
) -> dict:
    """Calculate worst-case request amplification in a DAG."""

    if entrypoint not in graph:
        raise ValueError(f"Unknown entrypoint: {entrypoint}")

    if type(requests) is not int or requests <= 0:
        raise ValueError("Requests must be a positive integer")

    if not nx.is_directed_acyclic_graph(graph):
        raise ValueError("Amplification requires an acyclic graph")

    attempts = {
        service: 0 for service in graph.nodes()
    }

    baseline = {
        service: 0 for service in graph.nodes()
    }

    attempts[entrypoint] = requests
    baseline[entrypoint] = requests

    edge_traffic = []

    # Process callers before their dependencies
    for source in nx.topological_sort(graph):

        for target in graph.successors(source):

            policy = graph[source][target]
            retries = policy.get("retries", 0)

            if type(retries) is not int or retries < 0:
                raise ValueError(
                    f"Invalid retries: {source} -> {target}"
                )

            max_attempts = retries + 1

            traffic = attempts[source] * max_attempts

            attempts[target] += traffic
            baseline[target] += baseline[source]

            edge_traffic.append({
                "source": source,
                "target": target,
                "retries": retries,
                "max_attempts": max_attempts,
                "attempts": traffic
            })

    service_results = []

    for service in graph.nodes():

        service_results.append({
            "service": service,
            "baseline_attempts": baseline[service],
            "attempts": attempts[service],
            "amplification": attempts[service] / requests,
            "retry_overhead": attempts[service] - baseline[service],
            "retry_multiplier": (
                attempts[service] / baseline[service]
                if baseline[service] else 0
            )
        })

    service_results.sort(
        key=lambda item: item["attempts"],
        reverse=True
    )

    total_attempts = sum(attempts.values())
    total_baseline = sum(baseline.values())

    return {
        "entrypoint": entrypoint,
        "original_requests": requests,
        "total_attempts": total_attempts,
        "total_baseline": total_baseline,
        "total_retry_overhead": total_attempts - total_baseline,
        "system_amplification": total_attempts / requests,
        "retry_multiplier": total_attempts / total_baseline,
        "service_results": service_results,
        "edge_traffic": edge_traffic
    }
