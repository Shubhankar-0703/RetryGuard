import math
import time

from typing import Callable


DEADLINE_HEADER = "X-Deadline-Ms"


class DeadlineExceeded(TimeoutError):
    pass


class Deadline:

    def __init__(
        self,
        deadline_ms: float,
        wall_clock: Callable[[], float] = time.time,
        monotonic_clock: Callable[[], float] = time.monotonic
    ):

        if (
            isinstance(deadline_ms, bool)
            or not isinstance(deadline_ms, (int, float))
            or not math.isfinite(deadline_ms)
            or deadline_ms <= 0
        ):
            raise ValueError("Invalid deadline")

        self.deadline_ms = deadline_ms
        self._clock = monotonic_clock

        remaining_seconds = max(
            0.0,
            deadline_ms / 1000 - wall_clock()
        )

        self._expires_at = (
            monotonic_clock() + remaining_seconds
        )

    @classmethod
    def from_timeout(
        cls,
        timeout_ms: float,
        wall_clock: Callable[[], float] = time.time,
        monotonic_clock: Callable[[], float] = time.monotonic
    ):

        if (
            isinstance(timeout_ms, bool)
            or not isinstance(timeout_ms, (int, float))
            or not math.isfinite(timeout_ms)
            or timeout_ms <= 0
        ):
            raise ValueError(
                "Timeout must be positive and finite"
            )

        return cls(
            deadline_ms=wall_clock() * 1000 + timeout_ms,
            wall_clock=wall_clock,
            monotonic_clock=monotonic_clock
        )

    @classmethod
    def from_header(
        cls,
        value: str,
        wall_clock: Callable[[], float] = time.time,
        monotonic_clock: Callable[[], float] = time.monotonic
    ):

        try:

            deadline_ms = float(value)

        except (TypeError, ValueError) as error:

            raise ValueError(
                "Invalid deadline header"
            ) from error

        return cls(
            deadline_ms=deadline_ms,
            wall_clock=wall_clock,
            monotonic_clock=monotonic_clock
        )

    @property
    def remaining_ms(self) -> float:

        return max(
            0.0,
            (self._expires_at - self._clock()) * 1000
        )

    @property
    def expired(self) -> bool:

        return self.remaining_ms <= 0

    def ensure_active(self):

        if self.expired:

            raise DeadlineExceeded(
                "Request deadline exceeded"
            )

    def effective_timeout_ms(
        self,
        configured_timeout_ms: float
    ) -> float:

        if (
            isinstance(configured_timeout_ms, bool)
            or not isinstance(configured_timeout_ms, (int, float))
            or not math.isfinite(configured_timeout_ms)
            or configured_timeout_ms <= 0
        ):
            raise ValueError("Invalid configured timeout")

        remaining = self.remaining_ms

        if remaining <= 0:

            raise DeadlineExceeded(
                "Request deadline exceeded"
            )

        return min(
            configured_timeout_ms,
            remaining
        )

    def can_retry(
        self,
        backoff_ms: float = 0,
        minimum_attempt_ms: float = 50
    ) -> bool:

        for value in (backoff_ms, minimum_attempt_ms):

            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
                or value < 0
            ):
                raise ValueError(
                    "Retry durations must be non-negative"
                )

        return self.remaining_ms > (
            backoff_ms + minimum_attempt_ms
        )

    def to_header(self) -> str:

        return str(math.floor(self.deadline_ms))

    def snapshot(self) -> dict:

        remaining = self.remaining_ms

        return {
            "deadline_ms": self.deadline_ms,
            "remaining_ms": round(remaining, 2),
            "expired": remaining <= 0
        }
