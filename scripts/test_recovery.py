import argparse
import asyncio
import json
import time

from pathlib import Path

from rich.console import Console
from rich.table import Table

from retryguard.lab.lifecycle import LabLifecycle
from retryguard.lab.sustained import run_window

from retryguard.lab.recovery import (
    count_states,
    summarize_phase,
    RecoveryTracker
)

from retryguard.lab.collector import (
    collect_metrics,
    collect_resilience_metrics,
    configure_failure
)

from retryguard.resilience.settings import (
    ResilienceSettings
)

from retryguard.optimization.engine import save_json


console = Console()


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--candidate",
        default="candidate_004"
    )

    parser.add_argument(
        "--phase-seconds",
        type=int,
        default=30
    )

    parser.add_argument(
        "--concurrency",
        type=int,
        default=10
    )

    parser.add_argument(
        "--output-dir",
        required=True
    )

    args = parser.parse_args()

    if min(
        args.phase_seconds,
        args.concurrency
    ) < 1:
        parser.error("Parameters must be positive")

    source = (
        Path("experiments/validation/final_001")
        / args.candidate
        / "settings.json"
    )

    settings = ResilienceSettings(
        **json.loads(source.read_text())
    )

    output = Path(args.output_dir)

    output.mkdir(
        parents=True,
        exist_ok=False
    )

    rows = []
    summaries = {}

    tracker = RecoveryTracker()

    with LabLifecycle(
        settings,
        log_directory=output / "logs"
    ):

        started = time.monotonic()

        for phase, probability in [
            ("healthy", 0.0),
            ("outage", 1.0),
            ("recovery", 0.0)
        ]:

            configure_failure(
                "database",
                probability,
                0
            )

            phase_started = time.monotonic()

            phase_rows = []

            console.rule(phase.upper())

            while (
                time.monotonic() - phase_started
                < args.phase_seconds
            ):

                before = collect_metrics()

                result = asyncio.run(
                    run_window(
                        duration=1.0,
                        concurrency=args.concurrency
                    )
                )

                after = collect_metrics()

                resilience = (
                    collect_resilience_metrics()
                )

                states = count_states(resilience)

                invocations = (
                    after["total_invocations"]
                    - before["total_invocations"]
                )

                elapsed = (
                    time.monotonic() - started
                )

                phase_elapsed = (
                    time.monotonic() - phase_started
                )

                row = {
                    **result,
                    "phase": phase,
                    "elapsed_seconds": elapsed,
                    "phase_elapsed_seconds":
                        phase_elapsed,
                    "service_invocations":
                        invocations,
                    "amplification": (
                        invocations / result["requests"]
                        if result["requests"] else 0
                    ),
                    "circuit_states": states,
                    "resilience": resilience
                }

                rows.append(row)
                phase_rows.append(row)

                if phase == "recovery":
                    tracker.observe(row)

                console.print(
                    f"{elapsed:6.2f}s | "
                    f"{phase:8s} | "
                    f"Success: "
                    f"{result['success_rate']:6.2f}% | "
                    f"Goodput: "
                    f"{result['goodput']:7.2f} | "
                    f"Amp: {row['amplification']:5.2f}x | "
                    f"Open: {states['open']} | "
                    f"Half-open: {states['half_open']}"
                )

                save_json(
                    output / "timeline.json",
                    rows
                )

            summaries[phase] = summarize_phase(
                phase_rows
            )

    recovery_time = tracker.recovery_time

    report = {
        "candidate_id": args.candidate,
        "settings": json.loads(source.read_text()),
        "phase_seconds": args.phase_seconds,
        "concurrency": args.concurrency,
        "summaries": summaries,
        **tracker.snapshot()
    }

    save_json(
        output / "recovery_report.json",
        report
    )

    table = Table(title="Recovery Experiment")

    for column in [
        "Phase",
        "Requests",
        "Success %",
        "Goodput",
        "Amplification",
        "Max Window P95"
    ]:
        table.add_column(column)

    for phase, result in summaries.items():

        table.add_row(
            phase,
            str(result["requests"]),
            f"{result['success_rate']:.2f}",
            f"{result['goodput']:.2f}",
            f"{result['amplification']:.2f}x",
            f"{result['max_window_p95_ms']:.2f}"
        )

    console.print(table)

    if recovery_time is None:

        console.print(
            "[red]Automatic recovery not confirmed[/red]"
        )

    else:

        console.print(
            "[green]Automatic recovery confirmed[/green]"
        )

        print(
            "First stable recovery window ended at:",
            f"{recovery_time:.3f}s after restoration"
        )


if __name__ == "__main__":
    main()
