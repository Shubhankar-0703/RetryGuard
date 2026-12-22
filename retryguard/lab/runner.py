import os
import argparse

import uvicorn

from retryguard.lab.registry import SERVICE_PORTS
from retryguard.lab.service import create_service


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "service",
        choices=list(SERVICE_PORTS)
    )

    args = parser.parse_args()

    app = create_service(args.service)

    uvicorn.run(
        app,
        host=os.getenv("RETRYGUARD_BIND_HOST", "127.0.0.1"),
        port=SERVICE_PORTS[args.service],
        log_level="warning"
    )


if __name__ == "__main__":
    main()
