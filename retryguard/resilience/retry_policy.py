import random

from dataclasses import dataclass


RETRYABLE_STATUS_CODES = frozenset({
    408,
    429,
    500,
    502,
    503,
    504
})


@dataclass(frozen=True)
class RetryPolicy:

    max_retries: int = 2
    base_delay_ms: int = 100
    max_delay_ms: int = 2000
    strategy: str = "exponential"
    jitter: bool = True

    def __post_init__(self):

        if type(self.max_retries) is not int or self.max_retries < 0:
            raise ValueError(
                "max_retries must be a non-negative integer"
            )

        if type(self.base_delay_ms) is not int or self.base_delay_ms < 0:
            raise ValueError(
                "base_delay_ms must be a non-negative integer"
            )

        if type(self.max_delay_ms) is not int:
            raise ValueError(
                "max_delay_ms must be an integer"
            )

        if self.max_delay_ms < self.base_delay_ms:
            raise ValueError(
                "Maximum delay cannot be below base delay"
            )

        if self.strategy not in {
            "immediate",
            "fixed",
            "exponential"
        }:
            raise ValueError("Invalid retry strategy")

        if type(self.jitter) is not bool:
            raise ValueError("jitter must be boolean")

    @property
    def max_attempts(self):

        return self.max_retries + 1

    def delay_ms(self, retry_number: int) -> float:

        if type(retry_number) is not int or retry_number < 1:
            raise ValueError(
                "Retry number must be a positive integer"
            )

        if self.strategy == "immediate":

            return 0.0

        if self.strategy == "fixed":

            delay = self.base_delay_ms

        else:

            delay = self.base_delay_ms

            for _ in range(retry_number - 1):

                if delay == 0 or delay >= self.max_delay_ms:
                    break

                delay = min(
                    self.max_delay_ms,
                    delay * 2
                )

        if self.jitter:

            delay = random.uniform(0, delay)

        return float(delay)

    def delay_seconds(self, retry_number: int) -> float:

        return self.delay_ms(retry_number) / 1000

    def should_retry(
        self,
        status_code: int,
        attempts_completed: int
    ) -> bool:

        return (
            attempts_completed < self.max_attempts
            and status_code in RETRYABLE_STATUS_CODES
        )
