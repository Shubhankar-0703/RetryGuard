import httpx

from retryguard.lab.lifecycle import LabLifecycle
from retryguard.lab.registry import SERVICE_PORTS
from retryguard.resilience.settings import ResilienceSettings


settings = ResilienceSettings(
    mode="protected",
    failure_threshold=20,
    recovery_timeout=0.5,
    retry_ratio=1.0,
    base_delay_ms=25,
    deadline_ms=1900
)

print("Starting automated microservices lab...")

with LabLifecycle(settings) as lab:

    print("All services healthy.")
    print("Runtime settings verified.")

    for service, port in SERVICE_PORTS.items():

        response = httpx.get(
            f"http://127.0.0.1:{port}/health"
        )

        response.raise_for_status()

        print(
            service,
            "| HTTP",
            response.status_code
        )

    response = httpx.get(
        "http://127.0.0.1:8000/process",
        timeout=5
    )

    response.raise_for_status()

    assert response.json()["success"] is True

    print("\nGateway request successful.")

print("\nAll microservices stopped automatically.")

lab.check_ports()

print("All six ports released.")
