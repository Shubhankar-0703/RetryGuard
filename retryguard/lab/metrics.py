from dataclasses import dataclass, asdict


@dataclass
class ServiceMetrics:

    received_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0

    outgoing_attempts: int = 0
    outgoing_retries: int = 0
    outgoing_failures: int = 0

    total_latency_ms: float = 0.0

    def snapshot(self) -> dict:

        result = asdict(self)

        completed = (
            self.successful_requests
            + self.failed_requests
        )

        result["average_latency_ms"] = round(
            self.total_latency_ms / completed
            if completed else 0,
            2
        )

        return result

    def reset(self):

        for field in self.__dataclass_fields__:
            setattr(self, field, 0)
