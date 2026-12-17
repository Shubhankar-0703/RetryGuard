import math
import os

from dataclasses import dataclass


@dataclass(frozen=True)
class ResilienceSettings:

    mode: str = "baseline"

    base_delay_ms: int = 100
    max_delay_ms: int = 2000

    failure_threshold: int = 5
    recovery_timeout: float = 10.0

    retry_ratio: float = 0.2
    budget_capacity: int = 20
    initial_tokens: int = 5

    deadline_ms: int = 2000
    minimum_attempt_ms: int = 50

    def __post_init__(self):

        if self.mode not in {"baseline", "protected"}:
            raise ValueError("Invalid resilience mode")

        if self.base_delay_ms < 0:
            raise ValueError("Invalid base delay")

        if self.max_delay_ms < self.base_delay_ms:
            raise ValueError("Invalid maximum delay")

        if self.failure_threshold < 1:
            raise ValueError("Invalid failure threshold")

        if (
            not math.isfinite(self.recovery_timeout)
            or self.recovery_timeout <= 0
        ):
            raise ValueError("Invalid recovery timeout")

        if not 0 <= self.retry_ratio <= 1:
            raise ValueError("Invalid retry ratio")

        if self.budget_capacity < 1:
            raise ValueError("Invalid budget capacity")

        if not 0 <= self.initial_tokens <= self.budget_capacity:
            raise ValueError("Invalid initial tokens")

        if self.deadline_ms <= 0:
            raise ValueError("Invalid deadline")

        if not 0 <= self.minimum_attempt_ms < self.deadline_ms:
            raise ValueError("Invalid minimum attempt duration")

    @property
    def enabled(self):

        return self.mode == "protected"

    @classmethod
    def from_env(cls):

        return cls(
            mode=os.getenv(
                "RETRYGUARD_MODE", "baseline"
            ),
            base_delay_ms=int(os.getenv(
                "RETRYGUARD_BASE_DELAY_MS", "100"
            )),
            max_delay_ms=int(os.getenv(
                "RETRYGUARD_MAX_DELAY_MS", "2000"
            )),
            failure_threshold=int(os.getenv(
                "RETRYGUARD_FAILURE_THRESHOLD", "5"
            )),
            recovery_timeout=float(os.getenv(
                "RETRYGUARD_RECOVERY_TIMEOUT", "10"
            )),
            retry_ratio=float(os.getenv(
                "RETRYGUARD_RETRY_RATIO", "0.2"
            )),
            budget_capacity=int(os.getenv(
                "RETRYGUARD_BUDGET_CAPACITY", "20"
            )),
            initial_tokens=int(os.getenv(
                "RETRYGUARD_INITIAL_TOKENS", "5"
            )),
            deadline_ms=int(os.getenv(
                "RETRYGUARD_DEADLINE_MS", "2000"
            )),
            minimum_attempt_ms=int(os.getenv(
                "RETRYGUARD_MINIMUM_ATTEMPT_MS", "50"
            ))
        )
