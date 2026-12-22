import pytest

from retryguard.lab.benchmark_report import display_benchmark


@pytest.fixture
def benchmark_data():
    load = {
        "requests": 100,
        "concurrency": 10,
        "successful": 95,
        "failed": 5,
        "success_rate": 95.0,
        "duration_seconds": 2.0,
        "throughput": 50.0,
        "average_latency_ms": 20.0,
        "p50_ms": 15.0,
        "p95_ms": 40.0,
        "p99_ms": 60.0,
        "status_codes": {
            "200": 95,
            "503": 5,
        },
        "errors": {},
    }

    metrics = {
        "total_invocations": 750,
        "total_retries": 50,
        "services": {
            "database": {
                "received_requests": 250,
                "successful_requests": 200,
                "failed_requests": 50,
                "outgoing_retries": 0,
            }
        },
    }

    return load, metrics


def test_report_title(benchmark_data, capsys):
    display_benchmark(*benchmark_data)

    output = capsys.readouterr().out

    assert "RetryGuard Performance Benchmark" in output


def test_performance_summary(benchmark_data, capsys):
    display_benchmark(*benchmark_data)

    output = capsys.readouterr().out

    assert "Performance Summary" in output
    assert "95.0%" in output
    assert "50.0 req/s" in output


def test_amplification_calculation(benchmark_data, capsys):
    display_benchmark(*benchmark_data)

    output = capsys.readouterr().out

    assert "7.50x" in output


def test_service_metrics(benchmark_data, capsys):
    display_benchmark(*benchmark_data)

    output = capsys.readouterr().out

    assert "Service-Level Metrics" in output
    assert "database" in output
    assert "2.50x" in output


def test_report_status_codes(benchmark_data, capsys):
    display_benchmark(*benchmark_data)

    output = capsys.readouterr().out

    assert "HTTP status codes" in output
    assert "200" in output
    assert "503" in output


def test_report_without_network_errors(benchmark_data, capsys):
    display_benchmark(*benchmark_data)

    output = capsys.readouterr().out

    assert "Network errors" not in output


def test_report_with_network_errors(benchmark_data, capsys):
    load, metrics = benchmark_data

    load["errors"] = {"ConnectError": 5}

    display_benchmark(load, metrics)

    output = capsys.readouterr().out

    assert "Network errors" in output
    assert "ConnectError" in output


def test_report_with_no_services(benchmark_data, capsys):
    load, metrics = benchmark_data

    metrics["services"] = {}

    display_benchmark(load, metrics)

    output = capsys.readouterr().out

    assert "Service-Level Metrics" in output
