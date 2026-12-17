import networkx as nx


def analyze_failure(graph: nx.DiGraph, failed_service: str) -> dict:
    """Calculate the potential blast radius of a service failure."""

    if failed_service not in graph:
        raise ValueError(f"Unknown service: {failed_service}")

    affected = nx.ancestors(graph, failed_service)
    affected.add(failed_service)

    total = graph.number_of_nodes()

    unaffected = set(graph.nodes()) - affected

    return {
        "failed_service": failed_service,
        "affected_services": sorted(affected),
        "unaffected_services": sorted(unaffected),
        "affected_count": len(affected),
        "total_services": total,
        "blast_radius": round(len(affected) / total * 100, 2)
    }


def rank_critical_services(graph: nx.DiGraph) -> list:
    """Rank services by potential failure impact."""

    results = [
        analyze_failure(graph, service)
        for service in graph.nodes()
    ]

    return sorted(
        results,
        key=lambda item: item["blast_radius"],
        reverse=True
    )
