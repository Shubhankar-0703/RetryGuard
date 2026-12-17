SERVICE_PORTS = {
    "gateway": 8000,
    "orders": 8001,
    "inventory": 8002,
    "payment": 8003,
    "database": 8004,
    "bank_api": 8005
}


def get_service_url(service: str) -> str:

    if service not in SERVICE_PORTS:
        raise ValueError(f"Unknown service: {service}")

    port = SERVICE_PORTS[service]

    return f"http://127.0.0.1:{port}"
