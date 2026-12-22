import argparse

import httpx

from retryguard.lab.collector import (
    collect_metrics,
    collect_resilience_metrics,
    configure_failure,
    reset_all_failures,
    reset_all_metrics,
    reset_all_resilience,
)
from retryguard.lab.registry import (
    SERVICE_PORTS,
    get_service_url,
)


def verify_health():
    with httpx.Client(timeout=5) as client:
        for service in SERVICE_PORTS:
            response = client.get(f"{get_service_url(service)}/health")

            response.raise_for_status()

            assert response.json()["status"] == "healthy"

            print(f"PASS: {service} is healthy")


def verify_mode(expected_mode):
    result = collect_resilience_metrics()

    assert result["mode"] == expected_mode, result

    print(f"PASS: execution mode is {expected_mode}")


def verify_healthy_request():
    reset_all_failures()
    reset_all_metrics()
    reset_all_resilience()

    response = httpx.get(
        f"{get_service_url('gateway')}/process",
        timeout=15,
    )

    response.raise_for_status()

    metrics = collect_metrics()

    assert metrics["total_invocations"] == 7, metrics
    assert metrics["total_retries"] == 0, metrics

    print("PASS: healthy request completed")
    print("PASS: healthy amplification is 7.0x")
    print("PASS: healthy request generated no retries")


def verify_database_failure():
    reset_all_metrics()
    reset_all_resilience()

    try:
        configure_failure(
            "database",
            probability=1.0,
            latency_ms=0,
        )

        response = httpx.get(
            f"{get_service_url('gateway')}/process",
            timeout=30,
        )

        assert response.status_code in {503, 504}, (
            response.status_code,
            response.text,
        )

        metrics = collect_metrics()

        assert metrics["services"]["database"]["failed_requests"] > 0, metrics

        print("PASS: database failure propagated")
        print(
            "Observed invocations:",
            metrics["total_invocations"],
        )
        print(
            "Observed retries:",
            metrics["total_retries"],
        )

    finally:
        reset_all_failures()


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--mode",
        required=True,
        choices=["baseline", "protected"],
    )

    args = parser.parse_args()

    print("=" * 60)
    print("RETRYGUARD DOCKER SMOKE TEST")
    print("=" * 60)

    verify_health()
    verify_mode(args.mode)
    verify_healthy_request()
    verify_database_failure()

    print("=" * 60)
    print("ALL SMOKE TESTS PASSED")
    print("=" * 60)


if __name__ == "__main__":
    main()
