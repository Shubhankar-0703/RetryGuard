"""Tests for reproducible benchmark documentation."""

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

SPEC = importlib.util.spec_from_file_location(
    "generate_benchmark_docs",
    ROOT / "scripts/generate_benchmark_docs.py",
)

generator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(generator)


@pytest.mark.parametrize(
    ("before", "after", "expected"),
    [
        (100, 50, 50),
        (100, 0, 100),
        (100, 100, 0),
        (100, 150, -50),
        (0, 10, None),
    ],
)
def test_reduction(before, after, expected):
    assert generator.reduction(before, after) == expected


@pytest.mark.parametrize("mode", ["baseline", "protected"])
def test_summary_scenarios(mode):
    data = generator.load_summary(mode)

    assert set(generator.SCENARIOS).issubset(data)


def test_comparison_table():
    baseline = generator.load_summary("baseline")
    protected = generator.load_summary("protected")

    table = generator.comparison_table(
        baseline,
        protected,
        "amplification",
    )

    assert "| Scenario |" in table

    for label in generator.SCENARIOS.values():
        assert label in table


def test_report_generation(tmp_path, monkeypatch):
    output = tmp_path / "benchmarks.md"

    monkeypatch.setattr(generator, "OUTPUT", output)

    generator.main()

    assert output.is_file()

    content = output.read_text()

    assert "# RetryGuard" in content
    assert "-97.65%" in content
    assert "50% failure amplification" in content
    assert "50% failure P95 latency" in content
    assert "50% failure completion throughput" in content
    assert "Slow database P95 time-to-fail" in content
    assert "zero successful root requests" in content
    assert "No formal confidence intervals" in content
    assert "No independent held-out topology validation" in content
    assert "No comprehensive mechanism ablation study" in content
    assert "## 9. Limitations" in content
    assert content.count("![") == 8


def test_deterministic_generation(tmp_path, monkeypatch):
    output = tmp_path / "benchmarks.md"

    monkeypatch.setattr(generator, "OUTPUT", output)

    generator.main()
    first = output.read_bytes()

    generator.main()
    second = output.read_bytes()

    assert first == second
