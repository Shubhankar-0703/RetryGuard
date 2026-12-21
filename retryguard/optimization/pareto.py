import math


OBJECTIVES = (
    "failure_rate",
    "p95_ms",
    "partial_amplification",
    "outage_amplification"
)


def extract_objectives(result):

    partial = result["summaries"]["failure_50"]
    outage = result["summaries"]["failure_100"]

    objectives = {
        "failure_rate":
            100 - partial["success_rate"]["mean"],

        "p95_ms":
            partial["p95_ms"]["mean"],

        "partial_amplification":
            partial["amplification"]["mean"],

        "outage_amplification":
            outage["amplification"]["mean"]
    }

    if any(
        not math.isfinite(value)
        for value in objectives.values()
    ):
        raise ValueError("Non-finite objective value")

    return objectives


def dominates(a, b):

    no_worse = all(
        a[key] <= b[key]
        for key in OBJECTIVES
    )

    strictly_better = any(
        a[key] < b[key]
        for key in OBJECTIVES
    )

    return no_worse and strictly_better


def find_pareto_frontier(results):

    feasible = [
        result
        for result in results
        if result["status"] == "completed"
        and result["evaluation"]["feasible"]
    ]

    points = [
        (result, extract_objectives(result))
        for result in feasible
    ]

    frontier = []

    for index, (candidate, objectives) in enumerate(points):

        dominated = any(
            dominates(other_objectives, objectives)
            for other_index, (_, other_objectives)
            in enumerate(points)
            if other_index != index
        )

        if not dominated:

            frontier.append({
                "candidate_id": candidate["candidate_id"],
                "settings": candidate["settings"],
                "objectives": objectives
            })

    return sorted(
        frontier,
        key=lambda item: item["candidate_id"]
    )


def analyze_dominance(results):

    feasible = [
        result
        for result in results
        if result["status"] == "completed"
        and result["evaluation"]["feasible"]
    ]

    points = [
        (result["candidate_id"], extract_objectives(result))
        for result in feasible
    ]

    analysis = []

    for candidate_id, objectives in points:

        dominated_by = [
            other_id
            for other_id, other_objectives in points
            if other_id != candidate_id
            and dominates(other_objectives, objectives)
        ]

        analysis.append({
            "candidate_id": candidate_id,
            "objectives": objectives,
            "dominated_by": dominated_by,
            "pareto_optimal": not dominated_by
        })

    return analysis
