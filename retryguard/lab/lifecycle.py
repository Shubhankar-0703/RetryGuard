import os
import socket
import subprocess
import sys
import time

from pathlib import Path

import httpx

from retryguard.lab.registry import SERVICE_PORTS
from retryguard.resilience.settings import ResilienceSettings


class LabLifecycle:

    def __init__(
        self,
        settings: ResilienceSettings,
        log_directory="logs/optimization",
        startup_timeout=20.0
    ):
        self.settings = settings
        self.log_directory = Path(log_directory)
        self.startup_timeout = startup_timeout

        self.processes = {}
        self.log_files = {}

    def check_ports(self):

        occupied = []

        for service, port in SERVICE_PORTS.items():

            with socket.socket(
                socket.AF_INET,
                socket.SOCK_STREAM
            ) as sock:

                sock.settimeout(0.2)

                if sock.connect_ex(
                    ("127.0.0.1", port)
                ) == 0:

                    occupied.append(
                        f"{service}:{port}"
                    )

        if occupied:

            raise RuntimeError(
                "Ports already occupied: "
                + ", ".join(occupied)
            )

    def build_environment(self):

        env = os.environ.copy()

        mapping = {
            "RETRYGUARD_MODE":
                self.settings.mode,

            "RETRYGUARD_FAILURE_THRESHOLD":
                self.settings.failure_threshold,

            "RETRYGUARD_RECOVERY_TIMEOUT":
                self.settings.recovery_timeout,

            "RETRYGUARD_RETRY_RATIO":
                self.settings.retry_ratio,

            "RETRYGUARD_BASE_DELAY_MS":
                self.settings.base_delay_ms,

            "RETRYGUARD_MAX_DELAY_MS":
                self.settings.max_delay_ms,

            "RETRYGUARD_BUDGET_CAPACITY":
                self.settings.budget_capacity,

            "RETRYGUARD_INITIAL_TOKENS":
                self.settings.initial_tokens,

            "RETRYGUARD_DEADLINE_MS":
                self.settings.deadline_ms,

            "RETRYGUARD_MINIMUM_ATTEMPT_MS":
                self.settings.minimum_attempt_ms
        }

        env.update({
            key: str(value)
            for key, value in mapping.items()
        })

        return env

    def start(self):

        if self.processes:
            raise RuntimeError("Lab already started")

        self.check_ports()

        self.log_directory.mkdir(
            parents=True,
            exist_ok=True
        )

        env = self.build_environment()

        try:

            for service in SERVICE_PORTS:

                log_path = (
                    self.log_directory
                    / f"{service}.log"
                )

                log_file = log_path.open("w")

                self.log_files[service] = log_file

                process = subprocess.Popen(
                    [
                        sys.executable,
                        "-m",
                        "retryguard.lab.runner",
                        service
                    ],
                    env=env,
                    stdout=log_file,
                    stderr=subprocess.STDOUT
                )

                self.processes[service] = process

            self.wait_until_healthy()

            self.verify_settings()

        except BaseException:

            self.stop()
            raise

        return self

    def wait_until_healthy(self):

        deadline = (
            time.monotonic()
            + self.startup_timeout
        )

        with httpx.Client(timeout=0.5) as client:

            while time.monotonic() < deadline:

                healthy = set()

                for service, process in (
                    self.processes.items()
                ):

                    if process.poll() is not None:

                        raise RuntimeError(
                            f"{service} exited with "
                            f"code {process.returncode}. "
                            f"Check {self.log_directory}"
                        )

                    port = SERVICE_PORTS[service]

                    try:

                        response = client.get(
                            f"http://127.0.0.1:{port}/health"
                        )

                        if response.is_success:
                            healthy.add(service)

                    except httpx.RequestError:
                        pass

                if len(healthy) == len(SERVICE_PORTS):
                    return

                time.sleep(0.2)

        raise RuntimeError(
            "Lab startup timed out"
        )

    def verify_settings(self):

        from dataclasses import asdict

        expected = asdict(self.settings)

        with httpx.Client(timeout=2) as client:

            for service, port in SERVICE_PORTS.items():

                response = client.get(
                    f"http://127.0.0.1:{port}/resilience"
                )

                response.raise_for_status()

                actual = response.json()["settings"]

                for key, value in expected.items():

                    if actual.get(key) != value:

                        raise RuntimeError(
                            f"{service}: {key} mismatch. "
                            f"Expected {value}, "
                            f"received {actual.get(key)}"
                        )

    def stop(self):

        for process in self.processes.values():

            if process.poll() is None:

                try:
                    process.terminate()
                except ProcessLookupError:
                    pass

        for process in self.processes.values():

            try:

                process.wait(timeout=5)

            except subprocess.TimeoutExpired:

                process.kill()
                process.wait()

        for log_file in self.log_files.values():

            log_file.close()

        self.processes.clear()
        self.log_files.clear()

    def __enter__(self):

        return self.start()

    def __exit__(
        self,
        exc_type,
        exc_value,
        traceback
    ):

        self.stop()

        return False
