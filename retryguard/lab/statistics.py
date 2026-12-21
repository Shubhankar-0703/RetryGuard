from statistics import mean, median, stdev


def summarize_values(values):

    if not values:
        raise ValueError("No observations supplied")

    return {
        "mean": round(mean(values), 4),
        "median": round(median(values), 4),
        "stddev": round(
            stdev(values) if len(values) > 1 else 0,
            4
        ),
        "min": round(min(values), 4),
        "max": round(max(values), 4),
        "samples": len(values)
    }


def extract_metrics(result):

    performance = result["performance"]
    metrics = result["metrics"]
    resilience = result["resilience"]

    return {
        "success_rate": performance["success_rate"],
        "throughput": performance["throughput"],
        "average_latency_ms": (
            performance["average_latency_ms"]
        ),
        "p50_ms": performance["p50_ms"],
        "p95_ms": performance["p95_ms"],
        "p99_ms": performance["p99_ms"],
        "total_invocations": (
            metrics["total_invocations"]
        ),
        "total_retries": metrics["total_retries"],
        "amplification": (
            result["observed_amplification"]
        ),
        "circuit_rejections": (
            resilience["total_circuit_rejections"]
        ),
        "budget_rejections": (
            resilience["total_budget_rejections"]
        ),
        "database_invocations": (
            metrics["services"]["database"]
            ["received_requests"]
        ),
        "bank_api_invocations": (
            metrics["services"]["bank_api"]
            ["received_requests"]
        )
    }


def summarize_trials(results):

    if not results:
        raise ValueError("No trial results")

    extracted = [
        extract_metrics(result)
        for result in results
    ]

    return {
        metric: summarize_values([
            row[metric]
            for row in extracted
        ])
        for metric in extracted[0]
    }


def percentage_reduction(baseline, protected):

    if baseline == 0:
        return None

    return round(
        (baseline - protected)
        / baseline * 100,
        4
    )


def compare_summaries(baseline, protected):

    return {
        metric: {
            "baseline": baseline[metric]["mean"],
            "protected": protected[metric]["mean"],
            "reduction_percent": percentage_reduction(
                baseline[metric]["mean"],
                protected[metric]["mean"]
            )
        }
        for metric in baseline
        if metric in protected
    }
