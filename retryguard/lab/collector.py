import httpx

from retryguard.lab.registry import (
    SERVICE_PORTS,
    get_service_url
)


def collect_metrics() -> dict:

    services = {}

    with httpx.Client(timeout=5) as client:

        for service in SERVICE_PORTS:

            response = client.get(
                f"{get_service_url(service)}/metrics"
            )

            response.raise_for_status()

            services[service] = response.json()

    return {
        "services": services,
        "total_invocations": sum(
            data["received_requests"]
            for data in services.values()
        ),
        "total_retries": sum(
            data["outgoing_retries"]
            for data in services.values()
        ),
        "total_outgoing_attempts": sum(
            data["outgoing_attempts"]
            for data in services.values()
        ),
        "total_failed_invocations": sum(
            data["failed_requests"]
            for data in services.values()
        )
    }


def reset_all_metrics():

    with httpx.Client(timeout=5) as client:

        for service in SERVICE_PORTS:

            response = client.post(
                f"{get_service_url(service)}/metrics/reset"
            )

            response.raise_for_status()


def configure_failure(
    service: str,
    probability: float,
    latency_ms: int = 0
):

    response = httpx.post(
        f"{get_service_url(service)}/settings",
        json={
            "failure_probability": probability,
            "latency_ms": latency_ms
        },
        timeout=5
    )

    response.raise_for_status()

    return response.json()


def reset_all_failures():

    for service in SERVICE_PORTS:

        configure_failure(service, 0.0, 0)


def collect_resilience_metrics() -> dict:

    services = {}

    with httpx.Client(timeout=5) as client:

        for service in SERVICE_PORTS:

            response = client.get(
                f"{get_service_url(service)}/resilience"
            )

            response.raise_for_status()

            services[service] = response.json()

    modes = {
        data["mode"]
        for data in services.values()
    }

    if len(modes) != 1:
        raise RuntimeError(
            "Microservices are running in mixed execution modes"
        )

    breakers = [
        breaker
        for data in services.values()
        for breaker in data["circuit_breakers"].values()
    ]

    budgets = [
        budget
        for data in services.values()
        for budget in data["retry_budgets"].values()
    ]

    return {
        "mode": modes.pop(),
        "services": services,
        "total_circuit_rejections": sum(
            item["blocked_requests"]
            for item in breakers
        ),
        "total_circuit_openings": sum(
            item["times_opened"]
            for item in breakers
        ),
        "total_budget_rejections": sum(
            item["denied_retries"]
            for item in budgets
        ),
        "total_budget_approved_retries": sum(
            item["allowed_retries"]
            for item in budgets
        )
    }


def reset_all_resilience():

    with httpx.Client(timeout=5) as client:

        for service in SERVICE_PORTS:

            response = client.post(
                f"{get_service_url(service)}/resilience/reset"
            )

            response.raise_for_status()
