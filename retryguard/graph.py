import networkx as nx


def build_graph(config: dict) -> nx.DiGraph:
    """Convert service configuration into a directed graph."""

    graph = nx.DiGraph()
    services = config["services"]

    if not isinstance(services, dict) or not services:
        raise ValueError("Services must be a non-empty mapping")

    # Register all services as vertices
    for service in services:
        graph.add_node(service)

    # Register communication dependencies as edges
    for service, details in services.items():

        dependencies = details.get("dependencies", [])

        for dependency in dependencies:

            target = dependency["service"]
            retries = dependency.get("retries", 0)
            timeout = dependency.get("timeout_ms", 1000)

            if target not in services:
                raise ValueError(
                    f"Unknown dependency: {service} -> {target}"
                )

            if graph.has_edge(service, target):
                raise ValueError(
                    f"Duplicate dependency: {service} -> {target}"
                )

            if type(retries) is not int or retries < 0:
                raise ValueError(
                    f"Invalid retry count: {service} -> {target}"
                )

            if type(timeout) is not int or timeout <= 0:
                raise ValueError(
                    f"Invalid timeout: {service} -> {target}"
                )

            graph.add_edge(
                service,
                target,
                retries=retries,
                timeout_ms=timeout,
                max_attempts=retries + 1
            )

    entrypoint = config["system"]["entrypoint"]

    if entrypoint not in graph:
        raise ValueError(f"Unknown entrypoint: {entrypoint}")

    if not nx.is_directed_acyclic_graph(graph):
        cycle = nx.find_cycle(graph)
        raise ValueError(f"Circular dependency detected: {cycle}")

    return graph


def get_execution_order(graph: nx.DiGraph) -> list:
    """Return a caller-before-callee topological ordering."""

    return list(nx.topological_sort(graph))


def get_dependencies(graph: nx.DiGraph, service: str) -> list:
    """Return direct downstream dependencies."""

    return sorted(graph.successors(service))


def get_dependents(graph: nx.DiGraph, service: str) -> list:
    """Return direct upstream dependents."""

    return sorted(graph.predecessors(service))


def get_all_paths(
    graph: nx.DiGraph,
    source: str,
    target: str
) -> list:
    """Return all simple paths between two services."""

    return list(nx.all_simple_paths(graph, source, target))
