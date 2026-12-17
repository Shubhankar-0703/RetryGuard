import socket
import subprocess
import sys
import time

from pathlib import Path

import httpx

from retryguard.lab.registry import (
    SERVICE_PORTS,
    get_service_url
)



def check_ports():

    occupied = []

    for service, port in SERVICE_PORTS.items():

        with socket.socket(
            socket.AF_INET,
            socket.SOCK_STREAM
        ) as sock:

            sock.settimeout(0.5)

            if sock.connect_ex(("127.0.0.1", port)) == 0:
                occupied.append(f"{service}: {port}")

    if occupied:
        raise RuntimeError(
            "Ports already occupied: " + ", ".join(occupied)
        )


def main():

    check_ports()

    processes = []
    log_files = []

    Path("logs").mkdir(exist_ok=True)

    try:

        for service, port in SERVICE_PORTS.items():

            log = open(f"logs/{service}.log", "w")
            log_files.append(log)

            process = subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "retryguard.lab.runner",
                    service
                ],
                stdout=log,
                stderr=log
            )

            processes.append(process)

            print(f"Starting {service} on port {port}")

        deadline = time.monotonic() + 20

        pending = set(SERVICE_PORTS)

        with httpx.Client(timeout=0.5) as client:

            while pending and time.monotonic() < deadline:

                if any(p.poll() is not None for p in processes):
                    raise RuntimeError(
                        "A service exited. Check logs/"
                    )

                for service in list(pending):

                    try:

                        response = client.get(
                            f"{get_service_url(service)}/health"
                        )

                        if response.is_success:
                            pending.remove(service)

                    except httpx.RequestError:
                        pass

                time.sleep(0.2)

        if pending:
            raise RuntimeError(
                f"Services failed to start: {sorted(pending)}"
            )

        print("\nAll services are healthy.")
        print("Press Ctrl+C to stop the lab.\n")

        while True:

            if any(p.poll() is not None for p in processes):
                raise RuntimeError("A service stopped unexpectedly")

            time.sleep(1)

    except KeyboardInterrupt:

        print("\nStopping RetryGuard lab...")

    finally:

        for process in processes:

            if process.poll() is None:
                process.terminate()

        for process in processes:

            try:
                process.wait(timeout=5)

            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()

        for log in log_files:
            log.close()

        print("All lab processes stopped.")


if __name__ == "__main__":
    main()
