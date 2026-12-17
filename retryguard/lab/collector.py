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
