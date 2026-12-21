import json

from unittest.mock import patch

import pytest

from retryguard.optimization.engine import (
    OptimizationEngine,
    save_json
)

from retryguard.optimization.search_space import (
    SearchSpace
)


@pytest.fixture
def candidate():

    return list(
        SearchSpace().generate()
    )[11]


@pytest.fixture
def engine(tmp_path):

    return OptimizationEngine(
        output_directory=tmp_path / "search"
    )


def mock_summary(trials):

    scenario = trials[0]["scenario"]

    if scenario == "failure_50":

        return {
            "success_rate": {"mean": 100},
            "amplification": {"mean": 9.38},
            "p95_ms": {"mean": 102.03}
        }

    return {
        "amplification": {"mean": 2.26}
    }


def mock_trial(**kwargs):

    return {
        "scenario": kwargs["scenario"],
        "trial": kwargs["trial"]
    }


@pytest.mark.parametrize(
    "parameter,value",
    [
        ("requests", 0),
        ("concurrency", -1),
        ("trials", 0),
        ("requests", True),
        ("trials", 1.5)
    ]
)
def test_invalid_parameters(
    tmp_path,
    parameter,
    value
):

    with pytest.raises(ValueError):

        OptimizationEngine(
            tmp_path,
            **{parameter: value}
        )


def test_save_json(tmp_path):

    path = tmp_path / "nested" / "result.json"

    save_json(path, {"success": True})

    assert json.loads(
        path.read_text()
    ) == {"success": True}


def test_save_json_replaces_existing(tmp_path):

    path = tmp_path / "result.json"

    save_json(path, {"value": 1})
    save_json(path, {"value": 2})

    assert json.loads(
        path.read_text()
    )["value"] == 2

    assert not path.with_suffix(".tmp").exists()


def test_successful_candidate(engine, candidate):

    with patch(
        "retryguard.optimization.engine.LabLifecycle"
    ), patch(
        "retryguard.optimization.engine.run_trial",
        side_effect=mock_trial
    ) as trial, patch(
        "retryguard.optimization.engine.summarize_trials",
        side_effect=mock_summary
    ):

        results = engine.run([candidate])

    assert len(results) == 1

    assert results[0]["status"] == "completed"

    assert results[0]["evaluation"]["feasible"]

    assert trial.call_count == 2


def test_result_files_created(engine, candidate):

    with patch(
        "retryguard.optimization.engine.LabLifecycle"
    ), patch(
        "retryguard.optimization.engine.run_trial",
        side_effect=mock_trial
    ), patch(
        "retryguard.optimization.engine.summarize_trials",
        side_effect=mock_summary
    ):

        engine.run([candidate])

    root = engine.output_directory

    directory = root / candidate.candidate_id

    assert (root / "search_results.json").exists()

    assert (directory / "settings.json").exists()

    assert (directory / "result.json").exists()

    assert (
        directory / "failure_50_trial_1.json"
    ).exists()

    assert (
        directory / "failure_100_trial_1.json"
    ).exists()


def test_candidate_failure_recorded(
    engine,
    candidate
):

    with patch(
        "retryguard.optimization.engine.LabLifecycle",
        side_effect=RuntimeError("Startup failed")
    ):

        results = engine.run([candidate])

    assert results[0]["status"] == "error"

    assert results[0]["error_type"] == "RuntimeError"

    assert results[0]["error"] == "Startup failed"


def test_existing_output_rejected(engine):

    engine.output_directory.mkdir()

    with pytest.raises(FileExistsError):

        engine.run([])


def test_callback_invoked(engine, candidate):

    observed = []

    with patch(
        "retryguard.optimization.engine.LabLifecycle",
        side_effect=RuntimeError("Test failure")
    ):

        engine.run(
            [candidate],
            on_result=observed.append
        )

    assert len(observed) == 1

    assert observed[0]["candidate_id"] == (
        candidate.candidate_id
    )


def test_search_continues_after_error(engine):

    candidates = list(
        SearchSpace().generate()
    )[:2]

    with patch(
        "retryguard.optimization.engine.LabLifecycle",
        side_effect=RuntimeError("Test failure")
    ):

        results = engine.run(candidates)

    assert len(results) == 2

    assert all(
        result["status"] == "error"
        for result in results
    )


def test_lifecycle_exits_on_trial_failure(
    engine,
    candidate
):

    with patch(
        "retryguard.optimization.engine.LabLifecycle"
    ) as lifecycle, patch(
        "retryguard.optimization.engine.run_trial",
        side_effect=RuntimeError("Benchmark failed")
    ):

        results = engine.run([candidate])

    assert results[0]["status"] == "error"

    lifecycle.return_value.__exit__.assert_called_once()
