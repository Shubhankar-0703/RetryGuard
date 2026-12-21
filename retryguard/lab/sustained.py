import asyncio
import math
import time

import httpx

from retryguard.lab.load_generator import (
    send_request,
    percentile
)

from retryguard.lab.registry import get_service_url


async def run_window(
    duration=1.0,
    concurrency=10,
    timeout=5.0
):

    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("Duration must be positive")

    if type(concurrency) is not int or concurrency < 1:
        raise ValueError("Concurrency must be positive")

    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("Timeout must be positive")

    results = []

    url = f"{get_service_url('gateway')}/process"

    async with httpx.AsyncClient(
        timeout=timeout,
        limits=httpx.Limits(
            max_connections=concurrency,
            max_keepalive_connections=concurrency
        )
    ) as client:

        started = time.monotonic()
        deadline = started + duration

        async def worker():

            while time.monotonic() < deadline:

                result = await send_request(
                    client,
                    url
                )

                results.append(result)

        await asyncio.gather(
            *(worker() for _ in range(concurrency))
        )

        elapsed = time.monotonic() - started

    successful = sum(
        result.success for result in results
    )

    total = len(results)

    latencies = [
        result.latency_ms
        for result in results
    ]

    return {
        "requests": total,
        "successful": successful,
        "failed": total - successful,
        "success_rate": (
            100 * successful / total
            if total else 0
        ),
        "duration_seconds": elapsed,
        "throughput": total / elapsed,
        "goodput": successful / elapsed,
        "p95_ms": percentile(latencies, 95),
        "p99_ms": percentile(latencies, 99)
    }
