import typer
import networkx as nx

from rich.console import Console
from rich.table import Table

from retryguard.config import load_config
from retryguard.graph import build_graph, get_all_paths
from retryguard.analyzer import (
    analyze_failure,
    rank_critical_services
)
from retryguard.amplification import calculate_amplification
from retryguard.report import display_amplification


app = typer.Typer(
    name="retryguard",
    help="Distributed retry amplification and failure analysis tool.",
    no_args_is_help=True,
    pretty_exceptions_show_locals=False
)

console = Console()
error_console = Console(stderr=True)

DEFAULT_CONFIG = "configs/services.yaml"


def load_system(config_path: str):

    try:
        config = load_config(config_path)
        graph = build_graph(config)

        return config, graph

    except (ValueError, OSError) as error:

        error_console.print(
            f"Error: {error}",
            style="bold red",
            markup=False
        )

        raise typer.Exit(code=1)


@app.command()
def validate(
    config: str = typer.Argument(DEFAULT_CONFIG)
):
    """Validate a distributed system configuration."""

    data, graph = load_system(config)

    console.print(
        "Configuration is valid.",
        style="bold green"
    )

    console.print(f"System: {data['system']['name']}")
    console.print(f"Services: {graph.number_of_nodes()}")
    console.print(f"Dependencies: {graph.number_of_edges()}")
    console.print("Circular dependencies: None")

    entrypoint = data["system"]["entrypoint"]

    reachable = nx.descendants(graph, entrypoint)
    reachable.add(entrypoint)

    unreachable = set(graph.nodes()) - reachable

    if unreachable:
        console.print(
            "Warning: Unreachable services: "
            + ", ".join(sorted(unreachable)),
            style="yellow"
        )


@app.command()
def analyze(
    config: str = typer.Argument(DEFAULT_CONFIG),
    requests: int = typer.Option(
        100,
        "--requests",
        "-r",
        min=1,
        help="Number of incoming requests"
    )
):
    """Calculate worst-case retry amplification."""

    data, graph = load_system(config)

    result = calculate_amplification(
        graph,
        data["system"]["entrypoint"],
        requests
    )

    display_amplification(result)


@app.command("blast-radius")
def blast_radius(
    config: str = typer.Argument(DEFAULT_CONFIG),
    service: str = typer.Option(
        ...,
        "--service",
        "-s",
        help="Service to simulate as failed"
    )
):
    """Analyze the potential impact of a service failure."""

    _, graph = load_system(config)

    try:
        result = analyze_failure(graph, service)

    except ValueError as error:

        error_console.print(
            str(error),
            style="red",
            markup=False
        )

        raise typer.Exit(code=1)

    console.rule("[bold red]Failure Analysis")

    console.print(f"Failed service: {service}")

    console.print(
        f"Potentially affected: "
        f"{result['affected_count']}/{result['total_services']}"
    )

    console.print(
        f"Blast radius: {result['blast_radius']}%",
        style="bold red"
    )

    console.print(
        "Affected services: "
        + ", ".join(result["affected_services"])
    )

    console.print(
        "Outside blast radius: "
        + ", ".join(result["unaffected_services"])
    )


@app.command()
def rank(
    config: str = typer.Argument(DEFAULT_CONFIG)
):
    """Rank services by potential failure impact."""

    _, graph = load_system(config)

    table = Table(title="Service Criticality Ranking")

    table.add_column("Rank", justify="right")
    table.add_column("Service", style="cyan")
    table.add_column("Affected", justify="right")
    table.add_column("Blast Radius", justify="right")

    for index, item in enumerate(
        rank_critical_services(graph),
        start=1
    ):

        table.add_row(
            str(index),
            item["failed_service"],
            str(item["affected_count"]),
            f"{item['blast_radius']}%"
        )

    console.print(table)


@app.command()
def paths(
    config: str = typer.Argument(DEFAULT_CONFIG),
    source: str = typer.Option(..., "--source"),
    target: str = typer.Option(..., "--target")
):
    """Discover dependency paths between services."""

    _, graph = load_system(config)

    if source not in graph or target not in graph:

        error_console.print(
            "Unknown source or target service.",
            style="red"
        )

        raise typer.Exit(code=1)

    result = get_all_paths(graph, source, target)

    if not result:

        console.print(
            "No dependency paths found.",
            style="yellow"
        )

        return

    console.print(f"Total paths: {len(result)}")

    for index, path in enumerate(result, start=1):

        console.print(
            f"Path {index}: {' -> '.join(path)}"
        )


@app.command()
def version():
    """Display the installed RetryGuard version."""

    from importlib.metadata import version as package_version

    console.print(
        f"RetryGuard v{package_version('retryguard')}",
        style="bold cyan"
    )




# Resilience CLI commands

@app.command("recommend")
def recommend_resilience(
    config: str = typer.Option(
        DEFAULT_CONFIG, "--config", "-c"
    )
):
    """Analyze resilience risks and recommend improvements."""

    from retryguard.config import load_config
    from retryguard.graph import build_graph
    from retryguard.resilience.recommender import generate_recommendations
    from retryguard.resilience.report import display_recommendations

    try:
        data = load_config(config)
        graph = build_graph(data)

        recommendations = generate_recommendations(
            graph,
            data["system"]["entrypoint"]
        )

        display_recommendations(recommendations)

    except (ValueError, OSError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(code=1)


@app.command("optimize")
def optimize_resilience(
    config: str = typer.Option(
        DEFAULT_CONFIG, "--config", "-c"
    ),
    requests: int = typer.Option(
        100, "--requests", "-r", min=1
    )
):
    """Compare theoretical retry policy alternatives."""

    from retryguard.config import load_config
    from retryguard.graph import build_graph
    from retryguard.resilience.optimizer import evaluate_retry_limits
    from retryguard.resilience.report import display_policy_comparison

    try:
        data = load_config(config)
        graph = build_graph(data)

        results = evaluate_retry_limits(
            graph,
            data["system"]["entrypoint"],
            requests
        )

        display_policy_comparison(results)

    except (ValueError, OSError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
