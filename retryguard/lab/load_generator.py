import asyncio
import math
import time

from dataclasses import dataclass
from collections import Counter

import httpx

from retryguard.lab.registry import get_service_url


@dataclass
class RequestResult:

    success: bool
    status_code: int
    latency_ms: float
    error: str = ""


def percentile(values: list[float], p: float) -> float:

    if not 0 <= p <= 100:
        raise ValueError("Invalid percentile")

    if not values:
        return 0.0

    values = sorted(values)

    index = max(
        0,
        math.ceil(p / 100 * len(values)) - 1
    )

    return round(values[index], 2)


async def send_request(
    client: httpx.AsyncClient,
    url: str
) -> RequestResult:

    start = time.perf_counter()

    try:

        response = await client.get(url)

        return RequestResult(
            success=response.is_success,
            status_code=response.status_code,
            latency_ms=(
                time.perf_counter() - start
            ) * 1000
        )

    except httpx.RequestError as error:

        return RequestResult(
            success=False,
            status_code=0,
            latency_ms=(
                time.perf_counter() - start
            ) * 1000,
            error=type(error).__name__
        )


async def generate_load(
    requests: int = 100,
    concurrency: int = 10,
    timeout: float = 30.0
) -> dict:

    if type(requests) is not int or requests < 1:
        raise ValueError("Requests must be positive")

    if type(concurrency) is not int or concurrency < 1:
        raise ValueError("Concurrency must be positive")

    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("Invalid timeout")

    concurrency = min(concurrency, requests)

    url = f"{get_service_url('gateway')}/process"

    results = []
    pending = iter(range(requests))

    limits = httpx.Limits(
        max_connections=concurrency,
        max_keepalive_connections=concurrency
    )

    async with httpx.AsyncClient(
        timeout=timeout,
        limits=limits
    ) as client:

        async def worker():

            for _ in pending:

                result = await send_request(client, url)

                results.append(result)

        start = time.perf_counter()

        await asyncio.gather(*[
            worker()
            for _ in range(concurrency)
        ])

        duration = time.perf_counter() - start

    latencies = [
        result.latency_ms
        for result in results
    ]

    successful = sum(
        result.success
        for result in results
    )

    failed = requests - successful

    return {
        "requests": requests,
        "concurrency": concurrency,
        "successful": successful,
        "failed": failed,
        "success_rate": round(
            successful / requests * 100, 2
        ),
        "duration_seconds": round(duration, 4),
        "throughput": round(
            requests / duration, 2
        ),
        "average_latency_ms": round(
            sum(latencies) / len(latencies), 2
        ),
        "min_latency_ms": round(min(latencies), 2),
        "max_latency_ms": round(max(latencies), 2),
        "p50_ms": percentile(latencies, 50),
        "p95_ms": percentile(latencies, 95),
        "p99_ms": percentile(latencies, 99),
        "status_codes": dict(Counter(
            result.status_code
            for result in results
        )),
        "errors": dict(Counter(
            result.error
            for result in results
            if result.error
        ))
    }
