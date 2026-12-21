import math


def count_states(snapshot):

    counts = {
        "closed": 0,
        "open": 0,
        "half_open": 0
    }

    for service in snapshot["services"].values():

        for breaker in service["circuit_breakers"].values():

            counts[breaker["state"]] += 1

    return counts


def summarize_phase(rows):

    requests = sum(r["requests"] for r in rows)

    successful = sum(
        r["successful"] for r in rows
    )

    duration = sum(
        r["duration_seconds"] for r in rows
    )

    invocations = sum(
        r["service_invocations"] for r in rows
    )

    return {
        "requests": requests,
        "successful": successful,
        "success_rate": (
            100 * successful / requests
            if requests else 0
        ),
        "goodput": (
            successful / duration
            if duration else 0
        ),
        "amplification": (
            invocations / requests
            if requests else 0
        ),
        "max_window_p95_ms": max(
            (r["p95_ms"] for r in rows),
            default=0
        )
    }


class RecoveryTracker:

    def __init__(
        self,
        required_windows=3,
        minimum_success_rate=99
    ):

        if (
            type(required_windows) is not int
            or required_windows < 1
        ):
            raise ValueError(
                "Required windows must be positive"
            )

        if (
            not math.isfinite(minimum_success_rate)
            or not 0 <= minimum_success_rate <= 100
        ):
            raise ValueError("Invalid success rate")

        self.required_windows = required_windows
        self.minimum_success_rate = minimum_success_rate

        self.consecutive_healthy = 0
        self.first_healthy_window = None

        self.recovery_time = None
        self.confirmation_time = None
        self.last_elapsed = -1

    def observe(self, row):

        elapsed = row["phase_elapsed_seconds"]

        if (
            not math.isfinite(elapsed)
            or elapsed < 0
            or elapsed < self.last_elapsed
        ):
            raise ValueError("Invalid observation time")

        self.last_elapsed = elapsed

        states = row["circuit_states"]

        healthy = (
            row["requests"] > 0
            and row["success_rate"]
                >= self.minimum_success_rate
            and states["open"] == 0
            and states["half_open"] == 0
        )

        if healthy:

            if self.consecutive_healthy == 0:
                self.first_healthy_window = elapsed

            self.consecutive_healthy += 1

        else:

            self.consecutive_healthy = 0
            self.first_healthy_window = None

        if (
            self.consecutive_healthy
                >= self.required_windows
            and self.recovery_time is None
        ):

            self.recovery_time = (
                self.first_healthy_window
            )

            self.confirmation_time = elapsed

        return self.recovered

    @property
    def recovered(self):

        return self.recovery_time is not None

    def snapshot(self):

        return {
            "automatic_recovery": self.recovered,
            "recovery_time_seconds":
                self.recovery_time,
            "confirmation_time_seconds":
                self.confirmation_time,
            "consecutive_healthy_windows":
                self.consecutive_healthy
        }
