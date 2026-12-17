from fastapi.testclient import TestClient

from retryguard.lab.service import create_service
from retryguard.lab.registry import get_service_url


def test_service_url():
    assert get_service_url("database") == (
        "http://127.0.0.1:8004"
    )


def test_health():

    with TestClient(create_service("database")) as client:

        response = client.get("/health")

        assert response.status_code == 200
        assert response.json()["status"] == "healthy"


def test_successful_request():

    with TestClient(create_service("database")) as client:

        response = client.get("/process")

        assert response.status_code == 200

        metrics = client.get("/metrics").json()

        assert metrics["received_requests"] == 1
        assert metrics["successful_requests"] == 1


def test_injected_failure():

    with TestClient(create_service("database")) as client:

        client.post(
            "/settings",
            json={
                "failure_probability": 1.0,
                "latency_ms": 0
            }
        )

        response = client.get("/process")

        assert response.status_code == 503

        metrics = client.get("/metrics").json()

        assert metrics["failed_requests"] == 1


def test_metrics_reset():

    with TestClient(create_service("database")) as client:

        client.get("/process")
        client.post("/metrics/reset")

        metrics = client.get("/metrics").json()

        assert metrics["received_requests"] == 0


def test_invalid_failure_probability():

    with TestClient(create_service("database")) as client:

        response = client.post(
            "/settings",
            json={"failure_probability": 1.5}
        )

        assert response.status_code == 422


def test_trace_propagation():

    with TestClient(create_service("database")) as client:

        response = client.get(
            "/process",
            headers={"X-Trace-ID": "test-trace-123"}
        )

        assert response.json()["trace_id"] == "test-trace-123"


def test_independent_service_metrics():

    with TestClient(create_service("database")) as first:
        with TestClient(create_service("bank_api")) as second:

            first.get("/process")

            assert first.get("/metrics").json()[
                "received_requests"
            ] == 1

            assert second.get("/metrics").json()[
                "received_requests"
            ] == 0
