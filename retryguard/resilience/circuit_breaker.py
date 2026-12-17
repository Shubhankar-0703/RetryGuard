import math
import time

from enum import Enum
from threading import Lock
from typing import Callable


class CircuitState(str, Enum):

    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


class CircuitBreaker:

    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: float = 10.0,
        clock: Callable[[], float] = time.monotonic
    ):

        if type(failure_threshold) is not int or failure_threshold < 1:
            raise ValueError(
                "Failure threshold must be a positive integer"
            )

        if not math.isfinite(recovery_timeout) or recovery_timeout <= 0:
            raise ValueError(
                "Recovery timeout must be positive and finite"
            )

        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout

        self._clock = clock
        self._lock = Lock()

        self._state = CircuitState.CLOSED
        self._failures = 0
        self._opened_at = None
        self._probe_active = False
        self._generation = 0

        self.allowed_requests = 0
        self.blocked_requests = 0
        self.times_opened = 0

    def _refresh_state(self):

        if self._state == CircuitState.OPEN:

            elapsed = self._clock() - self._opened_at

            if elapsed >= self.recovery_timeout:

                self._state = CircuitState.HALF_OPEN
                self._probe_active = False

    @property
    def state(self):

        with self._lock:

            self._refresh_state()

            return self._state

    def acquire(self):

        with self._lock:

            self._refresh_state()

            if self._state == CircuitState.OPEN:

                self.blocked_requests += 1

                return None

            if self._state == CircuitState.HALF_OPEN:

                if self._probe_active:

                    self.blocked_requests += 1

                    return None

                self._probe_active = True

            self.allowed_requests += 1

            return self._generation

    def _open(self):

        self._state = CircuitState.OPEN
        self._opened_at = self._clock()
        self._probe_active = False
        self._generation += 1
        self.times_opened += 1

    def record_success(self, token: int):

        with self._lock:

            if token != self._generation:
                return

            if self._state == CircuitState.HALF_OPEN:

                self._state = CircuitState.CLOSED
                self._generation += 1
                self._probe_active = False
                self._opened_at = None

            self._failures = 0

    def record_failure(self, token: int):

        with self._lock:

            if token != self._generation:
                return

            self._failures += 1

            if self._state == CircuitState.HALF_OPEN:

                self._open()

            elif self._failures >= self.failure_threshold:

                self._open()

    def abandon(self, token: int):

        with self._lock:

            if (
                token == self._generation
                and self._state == CircuitState.HALF_OPEN
            ):

                self._probe_active = False
                self._generation += 1

    def snapshot(self):

        with self._lock:

            self._refresh_state()

            return {
                "state": self._state.value,
                "consecutive_failures": self._failures,
                "failure_threshold": self.failure_threshold,
                "recovery_timeout": self.recovery_timeout,
                "allowed_requests": self.allowed_requests,
                "blocked_requests": self.blocked_requests,
                "times_opened": self.times_opened,
                "probe_active": self._probe_active
            }

    def reset(self):

        with self._lock:

            self._state = CircuitState.CLOSED
            self._failures = 0
            self._opened_at = None
            self._probe_active = False
            self._generation += 1

            self.allowed_requests = 0
            self.blocked_requests = 0
            self.times_opened = 0
