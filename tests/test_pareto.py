import pytest

from retryguard.optimization.pareto import (
    dominates,
    extract_objectives,
    find_pareto_frontier,
    analyze_dominance
)


def objectives(
    failure=0,
    latency=100,
    partial=9,
    outage=2
):
    return {
        "failure_rate": failure,
        "p95_ms": latency,
        "partial_amplification": partial,
        "outage_amplification": outage
    }


def candidate(
    name,
    success=100,
    latency=100,
    partial=9,
    outage=2,
    feasible=True
):
    return {
        "candidate_id": name,
        "status": "completed",
        "settings": {},
        "evaluation": {
            "feasible": feasible
        },
        "summaries": {
            "failure_50": {
                "success_rate": {"mean": success},
                "p95_ms": {"mean": latency},
                "amplification": {"mean": partial}
            },
            "failure_100": {
                "amplification": {"mean": outage}
            }
        }
    }


def test_strict_dominance():

    a = objectives(latency=80)
    b = objectives(latency=100)

    assert dominates(a, b)


def test_reverse_dominance_false():

    a = objectives(latency=80)
    b = objectives(latency=100)

    assert not dominates(b, a)


def test_equal_objectives_not_dominating():

    a = objectives()

    assert not dominates(a, a)


def test_competing_objectives():

    a = objectives(latency=80, outage=3)
    b = objectives(latency=100, outage=2)

    assert not dominates(a, b)
    assert not dominates(b, a)


def test_availability_objective():

    a = objectives(failure=0)
    b = objectives(failure=5)

    assert dominates(a, b)


def test_extract_objectives():

    result = candidate("A", success=95)

    obj = extract_objectives(result)

    assert obj["failure_rate"] == 5
    assert obj["p95_ms"] == 100
    assert obj["partial_amplification"] == 9
    assert obj["outage_amplification"] == 2


def test_single_candidate():

    frontier = find_pareto_frontier([
        candidate("A")
    ])

    assert len(frontier) == 1


def test_empty_frontier():

    assert find_pareto_frontier([]) == []


def test_dominated_candidate_removed():

    results = [
        candidate("A", latency=80),
        candidate("B", latency=100)
    ]

    frontier = find_pareto_frontier(results)

    assert len(frontier) == 1
    assert frontier[0]["candidate_id"] == "A"


def test_tradeoff_candidates_retained():

    results = [
        candidate("A", latency=80, outage=3),
        candidate("B", latency=100, outage=2)
    ]

    assert len(find_pareto_frontier(results)) == 2


def test_infeasible_candidate_excluded():

    results = [
        candidate("A", latency=50, feasible=False),
        candidate("B", latency=100)
    ]

    frontier = find_pareto_frontier(results)

    assert len(frontier) == 1
    assert frontier[0]["candidate_id"] == "B"


def test_error_candidate_excluded():

    results = [
        {"candidate_id": "A", "status": "error"},
        candidate("B")
    ]

    assert len(find_pareto_frontier(results)) == 1


def test_equal_candidates_retained():

    results = [
        candidate("A"),
        candidate("B")
    ]

    assert len(find_pareto_frontier(results)) == 2


def test_dominance_analysis():

    results = [
        candidate("A", latency=80),
        candidate("B", latency=100)
    ]

    analysis = analyze_dominance(results)

    assert analysis[0]["pareto_optimal"]
    assert not analysis[1]["pareto_optimal"]
    assert analysis[1]["dominated_by"] == ["A"]


def test_nonfinite_objective_rejected():

    result = candidate("A", latency=float("nan"))

    with pytest.raises(ValueError):
        extract_objectives(result)


def test_actual_screening_tradeoffs():

    results = [
        candidate("004", latency=91.81,
                  partial=9.36, outage=1.97),

        candidate("007", latency=71.21,
                  partial=9.13, outage=2.09),

        candidate("011", latency=66.87,
                  partial=9.46, outage=2.33),

        candidate("008", latency=100.30,
                  partial=9.54, outage=1.99),

        candidate("012", latency=126.25,
                  partial=9.97, outage=2.25)
    ]

    frontier = find_pareto_frontier(results)

    assert [
        item["candidate_id"]
        for item in frontier
    ] == ["004", "007", "011"]
