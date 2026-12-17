import httpx

from retryguard.lab.registry import get_service_url
from retryguard.lab.metrics import ServiceMetrics


async def call_dependency(
    client: httpx.AsyncClient,
    service: str,
    retries: int,
    timeout_ms: int,
    trace_id: str,
    metrics: ServiceMetrics
) -> dict:

    url = f"{get_service_url(service)}/process"

    max_attempts = retries + 1

    for attempt in range(max_attempts):

        metrics.outgoing_attempts += 1

        if attempt > 0:
            metrics.outgoing_retries += 1

        try:

            response = await client.get(
                url,
                headers={"X-Trace-ID": trace_id},
                timeout=timeout_ms / 1000
            )

            if response.is_success:

                return {
                    "service": service,
                    "success": True,
                    "attempts": attempt + 1
                }

        except httpx.RequestError:
            pass

        metrics.outgoing_failures += 1

    return {
        "service": service,
        "success": False,
        "attempts": max_attempts
    }
