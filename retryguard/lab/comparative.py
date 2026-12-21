import asyncio
import time
from datetime import datetime, timezone

from retryguard.lab.load_generator import generate_load

from retryguard.lab.collector import (
    collect_metrics,
    collect_resilience_metrics,
    reset_all_metrics,
    reset_all_resilience,
    reset_all_failures,
    configure_failure
)


SCENARIOS = {
    "healthy": {
        "probability": 0.0,
        "latency_ms": 0
    },
    "failure_10": {
        "probability": 0.1,
        "latency_ms": 0
    },
    "failure_50": {
        "probability": 0.5,
        "latency_ms": 0
    },
    "failure_100": {
        "probability": 1.0,
        "latency_ms": 0
    },
    "slow_database": {
        "probability": 0.0,
        "latency_ms": 1200
    }
}


def wait_until_idle(timeout=60):

    expires_at = time.monotonic() + timeout

    consecutive_idle = 0

    while time.monotonic() < expires_at:

        metrics = collect_metrics()

        active = sum(
            data["received_requests"]
            - data["successful_requests"]
            - data["failed_requests"]
            for data in metrics["services"].values()
        )

        if active == 0:

            consecutive_idle += 1

            if consecutive_idle >= 3:
                return metrics

        else:

            consecutive_idle = 0

        time.sleep(0.25)

    raise RuntimeError(
        "Services did not become idle"
    )


def run_trial(
    scenario,
    mode,
    trial,
    requests=100,
    concurrency=10,
    timeout=30
):

    if scenario not in SCENARIOS:
        raise ValueError("Unknown benchmark scenario")

    if mode not in {"baseline", "protected"}:
        raise ValueError("Invalid execution mode")

    configuration = SCENARIOS[scenario]

    runtime = collect_resilience_metrics()

    if runtime["mode"] != mode:

        raise RuntimeError(
            f"Expected {mode} mode, "
            f"found {runtime['mode']}"
        )

    wait_until_idle()

    reset_all_failures()
    reset_all_metrics()
    reset_all_resilience()

    try:

        configure_failure(
            "database",
            configuration["probability"],
            configuration["latency_ms"]
        )

        performance = asyncio.run(
            generate_load(
                requests=requests,
                concurrency=concurrency,
                timeout=timeout
            )
        )

        metrics = wait_until_idle()

        resilience = collect_resilience_metrics()

        return {
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),
            "mode": mode,
            "scenario": scenario,
            "trial": trial,
            "configuration": {
                **configuration,
                "requests": requests,
                "concurrency": concurrency,
                "timeout": timeout
            },
            "performance": performance,
            "metrics": metrics,
            "resilience": resilience,
            "observed_amplification": (
                metrics["total_invocations"]
                / requests
            )
        }

    finally:

        reset_all_failures()
