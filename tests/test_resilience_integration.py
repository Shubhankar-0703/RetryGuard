import time

import httpx
import pytest

from fastapi.testclient import TestClient

from retryguard.lab.service import create_service
from retryguard.resilience.settings import ResilienceSettings
from retryguard.resilience.deadline import Deadline


def protected_app(service="database", **kwargs):

    settings = ResilienceSettings(
        mode="protected",
        **kwargs
    )

    return create_service(
        service,
        resilience_settings=settings
    )


def test_baseline_mode():

    app = create_service(
        "database",
        resilience_settings=ResilienceSettings()
    )

    with TestClient(app) as client:

        response = client.get("/resilience")

        assert response.status_code == 200
        assert response.json()["mode"] == "baseline"


def test_protected_mode():

    with TestClient(protected_app()) as client:

        response = client.get("/resilience")

        assert response.json()["mode"] == "protected"


def test_protected_success():

    with TestClient(protected_app()) as client:

        response = client.get("/process")

        assert response.status_code == 200
        assert response.json()["success"]


def test_protected_injected_failure():

    with TestClient(protected_app()) as client:

        client.post(
            "/settings",
            json={
                "failure_probability": 1,
                "latency_ms": 0
            }
        )

        response = client.get("/process")

        assert response.status_code == 503


def test_expired_incoming_deadline():

    with TestClient(protected_app()) as client:

        response = client.get(
            "/process",
            headers={"X-Deadline-Ms": "1"}
        )

        assert response.status_code == 504


def test_invalid_deadline_header():

    with TestClient(protected_app()) as client:

        response = client.get(
            "/process",
            headers={"X-Deadline-Ms": "invalid"}
        )

        assert response.status_code == 400


def test_valid_incoming_deadline():

    deadline = Deadline.from_timeout(1000)

    with TestClient(protected_app()) as client:

        response = client.get(
            "/process",
            headers={
                "X-Deadline-Ms": deadline.to_header()
            }
        )

        assert response.status_code == 200


def test_local_deadline_enforced():

    app = protected_app(deadline_ms=100)

    with TestClient(app) as client:

        client.post(
            "/settings",
            json={"latency_ms": 1000}
        )

        response = client.get("/process")

        assert response.status_code == 504


def test_incoming_deadline_cannot_extend_local_limit():

    app = protected_app(deadline_ms=100)

    with TestClient(app) as client:

        client.post(
            "/settings",
            json={"latency_ms": 1000}
        )

        response = client.get(
            "/process",
            headers={
                "X-Deadline-Ms":
                    Deadline.from_timeout(10000).to_header()
            }
        )

        assert response.status_code == 504


def test_deadline_failure_metrics():

    with TestClient(protected_app()) as client:

        client.get(
            "/process",
            headers={"X-Deadline-Ms": "1"}
        )

        metrics = client.get("/metrics").json()

        assert metrics["received_requests"] == 1
        assert metrics["failed_requests"] == 1
        assert metrics["successful_requests"] == 0


def test_resilience_reset():

    with TestClient(protected_app()) as client:

        response = client.post("/resilience/reset")

        assert response.status_code == 200


def test_protected_trace_propagation():

    with TestClient(protected_app()) as client:

        response = client.get(
            "/process",
            headers={"X-Trace-ID": "integration-test"}
        )

        assert (
            response.json()["trace_id"]
            == "integration-test"
        )


@pytest.mark.parametrize(
    "mode,expected_attempts",
    [
        ("baseline", 3),
        ("protected", 1)
    ]
)
def test_dependency_client_switching(mode, expected_attempts):

    settings = ResilienceSettings(
        mode=mode,
        failure_threshold=1,
        base_delay_ms=0,
        max_delay_ms=0
    )

    app = create_service(
        "gateway",
        resilience_settings=settings
    )

    calls = []

    def handler(request):

        calls.append(request)

        return httpx.Response(503)

    with TestClient(app) as client:

        original_client = app.state.client

        mock_client = httpx.AsyncClient(
            transport=httpx.MockTransport(handler)
        )

        app.state.client = mock_client

        try:

            response = client.get("/process")

            assert response.status_code == 503
            assert len(calls) == expected_attempts

            if mode == "protected":

                state = client.get("/resilience").json()

                assert (
                    state["circuit_breakers"]["orders"]["state"]
                    == "open"
                )

                assert "X-Deadline-Ms" in calls[0].headers

        finally:

            client.portal.call(mock_client.aclose)

            app.state.client = original_client
