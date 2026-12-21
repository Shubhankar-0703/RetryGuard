import json
import time

from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from retryguard.lab.lifecycle import LabLifecycle
from retryguard.lab.comparative import run_trial
from retryguard.lab.statistics import summarize_trials

from retryguard.optimization.evaluator import (
    evaluate_screening
)


SCREENING_SCENARIOS = (
    "failure_50",
    "failure_100"
)


def save_json(path, data):

    path = Path(path)

    path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    temporary = path.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(
            data,
            indent=4,
            allow_nan=False
        )
    )

    temporary.replace(path)


class OptimizationEngine:

    def __init__(
        self,
        output_directory,
        requests=100,
        concurrency=10,
        trials=1
    ):

        for name, value in {
            "requests": requests,
            "concurrency": concurrency,
            "trials": trials
        }.items():

            if type(value) is not int or value < 1:

                raise ValueError(
                    f"{name} must be a positive integer"
                )

        self.output_directory = Path(
            output_directory
        )

        self.requests = requests
        self.concurrency = concurrency
        self.trials = trials

    def evaluate_candidate(self, candidate):

        started = time.perf_counter()

        candidate_directory = (
            self.output_directory
            / candidate.candidate_id
        )

        candidate_directory.mkdir(
            parents=True,
            exist_ok=False
        )

        settings = asdict(candidate.settings)

        save_json(
            candidate_directory / "settings.json",
            settings
        )

        summaries = {}

        try:

            with LabLifecycle(
                candidate.settings,
                log_directory=(
                    candidate_directory / "logs"
                )
            ):

                for scenario in SCREENING_SCENARIOS:

                    trials = []

                    for trial_number in range(
                        1,
                        self.trials + 1
                    ):

                        result = run_trial(
                            scenario=scenario,
                            mode="protected",
                            trial=trial_number,
                            requests=self.requests,
                            concurrency=self.concurrency
                        )

                        trials.append(result)

                        save_json(
                            candidate_directory
                            / (
                                f"{scenario}_trial_"
                                f"{trial_number}.json"
                            ),
                            result
                        )

                    summary = summarize_trials(trials)

                    summaries[scenario] = summary

                    save_json(
                        candidate_directory
                        / f"{scenario}_summary.json",
                        summary
                    )

            evaluation = evaluate_screening(
                summaries
            )

            result = {
                "candidate_id":
                    candidate.candidate_id,

                "status": "completed",

                "settings": settings,

                "summaries": summaries,

                "evaluation": evaluation,

                "duration_seconds": round(
                    time.perf_counter() - started,
                    4
                ),

                "timestamp": datetime.now(
                    timezone.utc
                ).isoformat()
            }

        except Exception as error:

            result = {
                "candidate_id":
                    candidate.candidate_id,

                "status": "error",

                "settings": settings,

                "summaries": summaries,

                "error_type":
                    type(error).__name__,

                "error": str(error),

                "duration_seconds": round(
                    time.perf_counter() - started,
                    4
                )
            }

        save_json(
            candidate_directory / "result.json",
            result
        )

        return result

    def run(self, candidates, on_result=None):

        self.output_directory.mkdir(
            parents=True,
            exist_ok=False
        )

        results = []

        for candidate in candidates:

            result = self.evaluate_candidate(
                candidate
            )

            results.append(result)

            save_json(
                self.output_directory
                / "search_results.json",
                results
            )

            if on_result is not None:

                on_result(result)

        return results
