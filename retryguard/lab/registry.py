import os


SERVICE_PORTS = {
    "gateway": 8000,
    "orders": 8001,
    "inventory": 8002,
    "payment": 8003,
    "database": 8004,
    "bank_api": 8005,
}


def get_service_url(service: str) -> str:
    """Resolve a service URL for local or container execution."""

    if service not in SERVICE_PORTS:
        raise ValueError(f"Unknown service: {service}")

    variable = f"RETRYGUARD_{service.upper()}_URL"

    configured_url = os.getenv(variable)

    if configured_url:
        return configured_url.rstrip("/")

    return f"http://127.0.0.1:{SERVICE_PORTS[service]}"
