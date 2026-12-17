from rich.console import Console
from rich.table import Table
from rich.panel import Panel


def display_benchmark(load: dict, metrics: dict):

    console = Console()

    requests = load["requests"]

    invocations = metrics["total_invocations"]

    amplification = invocations / requests

    console.print(
        Panel.fit(
            "RetryGuard Performance Benchmark",
            style="bold cyan"
        )
    )

    summary = Table(title="Performance Summary")

    summary.add_column("Metric")
    summary.add_column("Value", justify="right")

    rows = [
        ("Requests", requests),
        ("Concurrency", load["concurrency"]),
        ("Successful", load["successful"]),
        ("Failed", load["failed"]),
        ("Success rate", f'{load["success_rate"]}%'),
        ("Duration", f'{load["duration_seconds"]} s'),
        ("Throughput", f'{load["throughput"]} req/s'),
        ("Average latency", f'{load["average_latency_ms"]} ms'),
        ("P50 latency", f'{load["p50_ms"]} ms'),
        ("P95 latency", f'{load["p95_ms"]} ms'),
        ("P99 latency", f'{load["p99_ms"]} ms'),
        ("Total invocations", invocations),
        ("Total retries", metrics["total_retries"]),
        ("Observed amplification", f"{amplification:.2f}x")
    ]

    for name, value in rows:

        summary.add_row(name, str(value))

    console.print(summary)

    table = Table(title="Service-Level Metrics")

    for column in [
        "Service",
        "Received",
        "Success",
        "Failed",
        "Retries",
        "Amplification"
    ]:

        table.add_column(column)

    for service, data in metrics["services"].items():

        table.add_row(
            service,
            str(data["received_requests"]),
            str(data["successful_requests"]),
            str(data["failed_requests"]),
            str(data["outgoing_retries"]),
            f'{data["received_requests"] / requests:.2f}x'
        )

    console.print(table)

    console.print(
        f"HTTP status codes: {load['status_codes']}"
    )

    if load["errors"]:
        console.print(
            f"Network errors: {load['errors']}",
            style="yellow"
        )
