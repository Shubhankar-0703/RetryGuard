import argparse
import asyncio
import json
import math
import time

from datetime import datetime, timezone
from pathlib import Path

import httpx

from retryguard.lab.registry import SERVICE_PORTS
from retryguard.lab.load_generator import generate_load

from retryguard.lab.collector import (
    collect_metrics,
    reset_all_metrics,
    configure_failure,
    reset_all_failures
)

from retryguard.lab.benchmark_report import (
    display_benchmark
)


def wait_until_idle(timeout=60):

    deadline = time.monotonic() + timeout

    while time.monotonic() < deadline:

        metrics = collect_metrics()

        active = sum(
            data["received_requests"]
            - data["successful_requests"]
            - data["failed_requests"]
            for data in metrics["services"].values()
        )

        if active == 0:
            return metrics

        time.sleep(0.25)

    raise RuntimeError(
        "Services did not become idle. "
        "Restart the lab before benchmarking again."
    )


def main():

    parser = argparse.ArgumentParser(
        description="RetryGuard Benchmark Engine"
    )

    parser.add_argument(
        "--requests", type=int, default=100
    )

    parser.add_argument(
        "--concurrency", type=int, default=10
    )

    parser.add_argument(
        "--failure-service",
        choices=list(SERVICE_PORTS),
        default="database"
    )

    parser.add_argument(
        "--failure-probability",
        type=float,
        default=0.0
    )

    parser.add_argument(
        "--latency-ms",
        type=int,
        default=0
    )

    parser.add_argument(
        "--timeout",
        type=float,
        default=30.0
    )

    parser.add_argument(
        "--output",
        default=None
    )

    args = parser.parse_args()

    if args.requests < 1 or args.concurrency < 1:
        parser.error("Requests and concurrency must be positive")

    if not 0 <= args.failure_probability <= 1:
        parser.error("Failure probability must be between 0 and 1")

    if not 0 <= args.latency_ms <= 60000:
        parser.error("Latency must be between 0 and 60000")

    if not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error("Timeout must be positive and finite")

    try:

        wait_until_idle()

        reset_all_failures()

        reset_all_metrics()

        configure_failure(
            args.failure_service,
            args.failure_probability,
            args.latency_ms
        )

        print("Starting benchmark...")

        load = asyncio.run(
            generate_load(
                requests=args.requests,
                concurrency=args.concurrency,
                timeout=args.timeout
            )
        )

        metrics = wait_until_idle()

        display_benchmark(load, metrics)

        result = {
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),
            "configuration": vars(args),
            "performance": load,
            "metrics": metrics,
            "observed_amplification": round(
                metrics["total_invocations"]
                / args.requests,
                4
            )
        }

        if args.output:

            path = Path(args.output)

            path.parent.mkdir(
                parents=True,
                exist_ok=True
            )

            path.write_text(
                json.dumps(result, indent=4)
            )

            print(f"Results saved to {path}")

    except httpx.RequestError as error:

        raise SystemExit(
            f"Cannot communicate with lab: {error}"
        )

    finally:

        try:
            reset_all_failures()

        except httpx.HTTPError as error:
            print(f"Failure reset unsuccessful: {error}")


if __name__ == "__main__":
    main()
