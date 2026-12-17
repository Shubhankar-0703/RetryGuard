import math

from decimal import Decimal
from threading import Lock


class RetryBudget:

    def __init__(
        self,
        retry_ratio: float = 0.2,
        capacity: int = 20,
        initial_tokens: int = 5
    ):

        if (
            isinstance(retry_ratio, bool)
            or not isinstance(retry_ratio, (int, float))
            or not math.isfinite(retry_ratio)
            or not 0 <= retry_ratio <= 1
        ):
            raise ValueError(
                "Retry ratio must be between 0 and 1"
            )

        if type(capacity) is not int or capacity < 1:
            raise ValueError(
                "Capacity must be a positive integer"
            )

        if (
            type(initial_tokens) is not int
            or not 0 <= initial_tokens <= capacity
        ):
            raise ValueError("Invalid initial tokens")

        self.retry_ratio = Decimal(str(retry_ratio))
        self.capacity = Decimal(capacity)
        self.initial_tokens = Decimal(initial_tokens)

        self._tokens = self.initial_tokens
        self._lock = Lock()

        self._original_requests = 0
        self._allowed_retries = 0
        self._denied_retries = 0

    def record_request(self):

        with self._lock:

            self._original_requests += 1

            self._tokens = min(
                self.capacity,
                self._tokens + self.retry_ratio
            )

    def allow_retry(self) -> bool:

        with self._lock:

            if self._tokens >= 1:

                self._tokens -= 1
                self._allowed_retries += 1

                return True

            self._denied_retries += 1

            return False

    @property
    def available_tokens(self) -> float:

        with self._lock:

            return float(self._tokens)

    def snapshot(self) -> dict:

        with self._lock:

            total_attempted_retries = (
                self._allowed_retries
                + self._denied_retries
            )

            return {
                "retry_ratio": float(self.retry_ratio),
                "capacity": int(self.capacity),
                "available_tokens": float(self._tokens),
                "original_requests": self._original_requests,
                "allowed_retries": self._allowed_retries,
                "denied_retries": self._denied_retries,
                "total_attempted_retries": total_attempted_retries,
                "retry_denial_rate": round(
                    self._denied_retries
                    / total_attempted_retries * 100,
                    2
                ) if total_attempted_retries else 0.0,
                "observed_retry_ratio": round(
                    self._allowed_retries
                    / self._original_requests,
                    4
                ) if self._original_requests else None
            }

    def reset(self):

        with self._lock:

            self._tokens = self.initial_tokens

            self._original_requests = 0
            self._allowed_retries = 0
            self._denied_retries = 0
