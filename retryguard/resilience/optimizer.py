import networkx as nx

from retryguard.amplification import calculate_amplification


def cap_retries(
    graph: nx.DiGraph,
    max_retries: int
) -> nx.DiGraph:

    if type(max_retries) is not int or max_retries < 0:
        raise ValueError("Invalid retry limit")

    proposed = graph.copy()

    for _, _, data in proposed.edges(data=True):

        data["retries"] = min(
            data["retries"],
            max_retries
        )

        data["max_attempts"] = data["retries"] + 1

    return proposed


def compare_policies(
    graph: nx.DiGraph,
    entrypoint: str,
    max_retries: int = 1,
    requests: int = 100
) -> dict:

    proposed = cap_retries(
        graph,
        max_retries
    )

    before = calculate_amplification(
        graph,
        entrypoint,
        requests
    )

    after = calculate_amplification(
        proposed,
        entrypoint,
        requests
    )

    reduction = (
        before["total_attempts"]
        - after["total_attempts"]
    )

    changes = []

    for source, target, data in graph.edges(data=True):

        old = data["retries"]
        new = proposed[source][target]["retries"]

        if old != new:

            changes.append({
                "source": source,
                "target": target,
                "before": old,
                "after": new
            })

    return {
        "requests": requests,
        "retry_cap": max_retries,
        "before_attempts": before["total_attempts"],
        "after_attempts": after["total_attempts"],
        "before_amplification": before["system_amplification"],
        "after_amplification": after["system_amplification"],
        "avoided_attempts": reduction,
        "reduction_percent": round(
            reduction / before["total_attempts"] * 100,
            2
        ),
        "changes": changes
    }


def evaluate_retry_limits(
    graph: nx.DiGraph,
    entrypoint: str,
    requests: int = 100
) -> list[dict]:

    return [
        compare_policies(
            graph,
            entrypoint,
            max_retries=limit,
            requests=requests
        )
        for limit in [0, 1, 2]
    ]
