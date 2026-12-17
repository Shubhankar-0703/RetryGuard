from retryguard.amplification import calculate_amplification
from retryguard.report import display_amplification

from retryguard.config import load_config
from retryguard.graph import (
    build_graph,
    get_execution_order,
    get_all_paths
)
from retryguard.analyzer import (
    analyze_failure,
    rank_critical_services
)

from rich.console import Console
from rich.table import Table


console = Console()


def main():

    config = load_config("configs/services.yaml")
    graph = build_graph(config)

    console.rule("[bold cyan]RetryGuard v0.1.0")

    console.print(f"System: {config['system']['name']}")
    console.print(f"Services: {graph.number_of_nodes()}")
    console.print(f"Dependencies: {graph.number_of_edges()}")

    table = Table(title="Service Dependency Graph")

    table.add_column("Source", style="cyan")
    table.add_column("Target", style="magenta")
    table.add_column("Retries", justify="right")
    table.add_column("Max Attempts", justify="right")
    table.add_column("Timeout (ms)", justify="right")

    for source, target, data in graph.edges(data=True):

        table.add_row(
            source,
            target,
            str(data["retries"]),
            str(data["max_attempts"]),
            str(data["timeout_ms"])
        )

    console.print(table)

    console.rule("[bold cyan]Topological Order")

    console.print(
        " -> ".join(get_execution_order(graph))
    )

    console.rule("[bold cyan]Dependency Paths")

    paths = get_all_paths(
        graph,
        config["system"]["entrypoint"],
        "database"
    )

    for index, path in enumerate(paths, start=1):
        console.print(f"Path {index}: {' -> '.join(path)}")

    console.rule("[bold red]Failure Analysis")

    result = analyze_failure(graph, "database")

    console.print(f"Failed service: {result['failed_service']}")

    console.print(
        f"Potentially affected: {result['affected_count']}"
        f"/{result['total_services']}"
    )

    console.print(
        f"Blast radius: {result['blast_radius']}%"
    )

    console.print(
        "Affected: " + ", ".join(result["affected_services"])
    )

    console.print(
        "Outside blast radius: "
        + ", ".join(result["unaffected_services"])
    )

    ranking = Table(title="Service Criticality Ranking")

    ranking.add_column("Rank")
    ranking.add_column("Service")
    ranking.add_column("Affected Services")
    ranking.add_column("Blast Radius")

    for index, item in enumerate(
        rank_critical_services(graph),
        start=1
    ):

        ranking.add_row(
            str(index),
            item["failed_service"],
            str(item["affected_count"]),
            f"{item['blast_radius']}%"
        )

    console.print(ranking)


    result = calculate_amplification(
        graph,
        config["system"]["entrypoint"],
        requests=100
    )

    display_amplification(result)


if __name__ == "__main__":
    main()
