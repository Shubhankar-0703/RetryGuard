from dataclasses import dataclass, asdict

import networkx as nx

from retryguard.amplification import calculate_amplification


SEVERITY_ORDER = {
    "critical": 0,
    "high": 1,
    "medium": 2,
    "low": 3
}


@dataclass(frozen=True)
class Recommendation:

    rule: str
    severity: str
    target: str
    evidence: dict
    explanation: str
    action: str

    def to_dict(self):

        return asdict(self)


def generate_recommendations(
    graph: nx.DiGraph,
    entrypoint: str,
    amplification_threshold: float = 20,
    blast_radius_threshold: float = 50
) -> list[Recommendation]:

    if entrypoint not in graph:
        raise ValueError("Unknown entrypoint")

    if not nx.is_directed_acyclic_graph(graph):
        raise ValueError("Graph must be acyclic")

    if amplification_threshold <= 0:
        raise ValueError("Invalid amplification threshold")

    if not 0 <= blast_radius_threshold <= 100:
        raise ValueError("Invalid blast radius threshold")

    recommendations = []

    reachable = nx.descendants(graph, entrypoint)
    reachable.add(entrypoint)

    graph = graph.subgraph(reachable)

    result = calculate_amplification(
        graph,
        entrypoint,
        requests=1
    )

    # Rule 1: High amplification

    for service in result["service_results"]:

        name = service["service"]
        amplification = service["amplification"]

        if amplification >= amplification_threshold:

            recommendations.append(
                Recommendation(
                    rule="HIGH_AMPLIFICATION",
                    severity="critical",
                    target=name,
                    evidence={
                        "invocations_per_request": amplification,
                        "threshold": amplification_threshold
                    },
                    explanation=(
                        "The service receives excessive "
                        "worst-case request traffic."
                    ),
                    action=(
                        "Evaluate circuit breakers and "
                        "retry budgets on incoming edges."
                    )
                )
            )

    # Rule 2: Retry stacking

    for source, middle in graph.edges():

        first = graph[source][middle]

        for target in graph.successors(middle):

            second = graph[middle][target]

            if first["retries"] > 0 and second["retries"] > 0:

                multiplier = (
                    (first["retries"] + 1)
                    * (second["retries"] + 1)
                )

                recommendations.append(
                    Recommendation(
                        rule="RETRY_STACKING",
                        severity="high",
                        target=f"{source} -> {middle} -> {target}",
                        evidence={
                            "first_retries": first["retries"],
                            "second_retries": second["retries"],
                            "combined_attempt_multiplier": multiplier
                        },
                        explanation=(
                            "Retries at consecutive layers "
                            "multiply downstream traffic."
                        ),
                        action=(
                            "Coordinate retry ownership "
                            "across dependency layers."
                        )
                    )
                )

    # Rule 3: Timeout mismatch

    for source, middle in graph.edges():

        parent_timeout = graph[source][middle]["timeout_ms"]

        for target in graph.successors(middle):

            child = graph[middle][target]

            child_budget = (
                child["timeout_ms"]
                * (child["retries"] + 1)
            )

            if child_budget > parent_timeout:

                recommendations.append(
                    Recommendation(
                        rule="TIMEOUT_MISMATCH",
                        severity="high",
                        target=f"{source} -> {middle} -> {target}",
                        evidence={
                            "parent_timeout_ms": parent_timeout,
                            "child_attempt_budget_ms": child_budget,
                            "excess_ms": child_budget - parent_timeout
                        },
                        explanation=(
                            "The child can exhaust a larger "
                            "attempt budget than its caller allows."
                        ),
                        action=(
                            "Propagate deadlines and coordinate "
                            "downstream timeouts."
                        )
                    )
                )

    # Rule 4: Multiple dependency paths
    # Count paths using dynamic programming.

    path_counts = dict.fromkeys(graph.nodes(), 0)
    path_counts[entrypoint] = 1

    for source in nx.topological_sort(graph):

        for target in graph.successors(source):

            path_counts[target] += path_counts[source]

    for service, count in path_counts.items():

        if count > 1:

            recommendations.append(
                Recommendation(
                    rule="MULTIPLE_PATHS",
                    severity="high",
                    target=service,
                    evidence={
                        "dependency_paths": count
                    },
                    explanation=(
                        "Multiple execution paths converge "
                        "on this shared dependency."
                    ),
                    action=(
                        "Evaluate aggregate traffic limits "
                        "and shared-dependency protection."
                    )
                )
            )

    # Rule 5: Critical dependencies

    for service in graph.nodes():

        affected = nx.ancestors(graph, service)
        affected.add(service)

        blast_radius = (
            len(affected) / len(graph.nodes()) * 100
        )

        if blast_radius >= blast_radius_threshold:

            recommendations.append(
                Recommendation(
                    rule="CRITICAL_DEPENDENCY",
                    severity="high",
                    target=service,
                    evidence={
                        "affected_services": sorted(affected),
                        "blast_radius_percent": round(
                            blast_radius, 2
                        )
                    },
                    explanation=(
                        "Failure of this dependency can "
                        "affect a large part of the system."
                    ),
                    action=(
                        "Prioritize monitoring, isolation "
                        "and recovery mechanisms."
                    )
                )
            )

    # Rule 6: Excessive retries

    for source, target, data in graph.edges(data=True):

        if data["retries"] >= 2:

            recommendations.append(
                Recommendation(
                    rule="EXCESSIVE_RETRIES",
                    severity="medium",
                    target=f"{source} -> {target}",
                    evidence={
                        "current_retries": data["retries"],
                        "suggested_retries": 1
                    },
                    explanation=(
                        "Multiple retries may increase "
                        "cascading failure amplification."
                    ),
                    action=(
                        "Benchmark a lower retry limit "
                        "against transient failures."
                    )
                )
            )

    return sorted(
        recommendations,
        key=lambda item: (
            SEVERITY_ORDER[item.severity],
            item.rule,
            item.target
        )
    )
