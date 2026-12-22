# RetryGuard — Reproducibility Guide

## 1. Purpose

This guide describes how to reproduce the RetryGuard
distributed systems laboratory, execute controlled
experiments and regenerate benchmark documentation.

Recorded experimental results are included in the
repository for independent inspection.

New measurements may differ because of hardware,
operating systems, dependency versions, scheduling,
random failures and container runtime behavior.

## 2. Prerequisites

- Git
- Python 3.11 or Python 3.12
- Docker Engine and Docker Compose v2 for containerized execution
- Available local TCP ports 8000 through 8005
- A terminal with access to the repository

Docker is optional for native Python execution.

The original Docker experiments were conducted on
a local Apple Silicon machine using Colima with QEMU.

## 3. Repository Setup

Clone the repository:

```bash
git clone https://github.com/Shubhankar-0703/RetryGuard.git
cd RetryGuard
```

The repository is public and can be cloned without
GitHub authentication.

Create an isolated Python environment:

```bash
python3.12 -m venv .venv
source .venv/bin/activate

python -m pip install --upgrade pip
python -m pip install -e ".[dev,benchmark,security]"
```

Verify the installation:

```bash
python --version
python -m pip check
retryguard --help
```

The dependency declarations use version ranges.
Exact dependency resolution may change over time.

## 4. Static Graph Analysis

Validate the service configuration:

```bash
retryguard validate --help
```

Inspect the amplification analysis interface:

```bash
retryguard analyze --help
```

Inspect additional analysis commands:

```bash
retryguard blast-radius --help
retryguard recommend --help
retryguard optimize --help
```

The service dependency configuration is stored in:

    configs/services.yaml

For 100 root requests, the theoretical invocation
counts are:

| Retry cap | Invocations | Amplification |
|---|---:|---:|
| 0 | 700 | 7x |
| 1 | 3500 | 35x |
| 2 | 10300 | 103x |

These values represent theoretical graph calculations,
not measured runtime performance.

## 5. Native Distributed Lab

Start the baseline laboratory:

```bash
RETRYGUARD_MODE=baseline python scripts/run_lab.py
```

Keep the launcher running in a separate terminal.

The laboratory exposes six services:

| Service | Port |
|---|---:|
| Gateway | 8000 |
| Orders | 8001 |
| Inventory | 8002 |
| Payment | 8003 |
| Database | 8004 |
| Bank API | 8005 |

Verify service health:

```bash
for port in 8000 8001 8002 8003 8004 8005; do
    curl -fsS "http://127.0.0.1:${port}/health"
    printf '\n'
done
```

Submit a root request:

```bash
curl -sS http://127.0.0.1:8000/process
```

Inspect database metrics:

```bash
curl -sS http://127.0.0.1:8004/metrics
```

Stop the launcher using Ctrl+C before starting
another execution mode.

## 6. Recommended Protected Policy

Start the recommended experimental policy:

```bash
python scripts/run_policy.py --policy recommended
```

Inspect the effective resilience configuration:

```bash
curl -sS http://127.0.0.1:8000/resilience
```

The recommended policy is defined in:

    configs/policies/recommended.yaml

The alternative policy is defined in:

    configs/policies/alternative.yaml

Stop the launcher before switching policies.

## 7. Controlled Fault Injection

The database exposes a configurable fault-injection
interface.

Inspect the current settings:

```bash
curl -sS http://127.0.0.1:8004/settings
```

Inject a complete database failure:

```bash
curl -sS -X POST \
  http://127.0.0.1:8004/settings \
  -H "Content-Type: application/json" \
  -d '{"failure_probability":1.0,"latency_ms":0}'
```

Submit a request and inspect its outcome:

```bash
curl -sS http://127.0.0.1:8000/process
```

Restore normal database behavior:

```bash
curl -sS -X POST \
  http://127.0.0.1:8004/settings \
  -H "Content-Type: application/json" \
  -d '{"failure_probability":0.0,"latency_ms":0}'
```

Restoring the dependency does not necessarily
immediately close every open circuit breaker.

Protected execution must recover according to
its configured circuit breaker behavior.

## 8. Docker Execution

Validate the Compose configuration:

```bash
docker compose config --quiet
```

Build the runtime image:

```bash
docker build -t retryguard:0.1.0 .
```

Start baseline execution:

```bash
RETRYGUARD_MODE=baseline \
  docker compose up -d --wait --wait-timeout 120
```

Inspect container status:

```bash
docker compose ps
```

Execute the baseline integration smoke test:

```bash
python scripts/smoke_docker.py --mode baseline
```

Stop the baseline environment:

```bash
docker compose down --remove-orphans
```

Start protected execution:

```bash
RETRYGUARD_MODE=protected \
  docker compose up -d --wait --wait-timeout 120
```

Execute the protected integration smoke test:

```bash
python scripts/smoke_docker.py --mode protected
```

Stop the environment when finished:

```bash
docker compose down --remove-orphans
```

The supplied Compose configuration contains
experimental protected-policy defaults.

Inspect the resolved configuration before
conducting controlled comparisons.

## 9. Reproduce Comparative Benchmarks

Use a separate output directory to avoid
overwriting the original experimental evidence.

Start the baseline laboratory and execute:

```bash
python scripts/compare_benchmarks.py \
  --mode baseline \
  --requests 100 \
  --concurrency 10 \
  --trials 3 \
  --output-dir experiments/reproduction/docker
```

Stop baseline execution and start protected execution.

Execute the equivalent protected benchmark:

```bash
python scripts/compare_benchmarks.py \
  --mode protected \
  --requests 100 \
  --concurrency 10 \
  --trials 3 \
  --output-dir experiments/reproduction/docker
```

The comparative benchmark suite covers:

| Scenario | Database failure | Latency |
|---|---:|---:|
| Healthy | 0% | 0 ms |
| Partial failure | 10% | 0 ms |
| Partial failure | 50% | 0 ms |
| Complete outage | 100% | 0 ms |
| Slow database | 0% | 1200 ms |

The benchmark runner resets experimental state
between trials and collects service metrics.

The original Docker comparison contains 30 trials
and 3000 submitted root requests.

## 10. Expected Experimental Behavior

Exact throughput and latency values are not
expected to be identical across machines.

The recorded experiments demonstrate:

- Seven service invocations per healthy root request.
- Substantial retry amplification during baseline outages.
- Lower severe-failure amplification in protected mode.
- Additional latency costs during partial failures.
- Bounded request duration through deadline enforcement.
- Automatic recovery after the injected failure is removed.

Complete database outages remain unavailable
in both execution modes.

These are recorded observations and reproduction
targets, not universal acceptance guarantees.

## 11. Reproduce Policy Optimization

The optimization workflow consists of:

1. Define a discrete policy search space.
2. Execute candidate screening experiments.
3. Evaluate experimental feasibility constraints.
4. Calculate the Pareto frontier.
5. Validate finalist configurations.
6. Conduct sustained recovery experiments.

Inspect the available command-line options:

```bash
python scripts/search_policies.py --help
python scripts/analyze_pareto.py --help
python scripts/validate_finalists.py --help
python scripts/test_recovery.py --help
python scripts/compare_recovery.py --help
```

Use separate output directories wherever supported.

Inspect each script before executing it if its
output paths are fixed.

Do not overwrite the original search, validation
or recovery evidence.

## 12. Reproduce a Sustained Recovery Trial

Ensure no other native or containerized laboratory
is occupying the service ports.

Execute a recovery experiment:

```bash
python scripts/test_recovery.py \
  --candidate candidate_004 \
  --phase-seconds 30 \
  --concurrency 10 \
  --output-dir experiments/reproduction/recovery_004
```

Repeat using the alternative candidate:

```bash
python scripts/test_recovery.py \
  --candidate candidate_012 \
  --phase-seconds 30 \
  --concurrency 10 \
  --output-dir experiments/reproduction/recovery_012
```

These commands describe one reproduction trial
per candidate.

The original recovery comparison used three
trials per candidate.

## 13. Regenerate Benchmark Documentation

The benchmark documentation generator reads
the recorded Docker summary files.

```bash
python scripts/generate_benchmark_docs.py
```

The generated report is:

    docs/benchmarks.md

Verify deterministic generation:

```bash
python -m pytest \
  tests/test_generate_benchmark_docs.py -v
```

This does not rerun the original experiments.

New reproduction results are stored separately
and are not automatically substituted into the
original benchmark documentation.

## 14. Engineering Quality Gates

Run dependency consistency checks:

```bash
python -m pip check
```

Run static analysis and formatting checks:

```bash
ruff check .
ruff format --check .
```

Run the complete automated test suite:

```bash
python -m pytest tests/ \
  --cov=retryguard \
  --cov-branch \
  --cov-report=term-missing \
  --cov-fail-under=85 \
  -q
```

The recorded local quality snapshot contains:

| Metric | Result |
|---|---:|
| Passing tests | 454 |
| Package coverage | 85.72% |
| Required coverage | 85% |

Coverage is measured for the retryguard package,
not every script in the repository.

## 15. Runtime Dependency Security

Create a separate runtime audit environment:

```bash
python3.12 -m venv .venv-audit

.venv-audit/bin/python -m pip install ".[security]"

.venv-audit/bin/python -m pip check

.venv-audit/bin/python -m pip_audit
```

Audit findings depend on the installed dependency
versions and current vulnerability databases.

A successful dependency audit does not establish
complete application or container security.

Optional benchmark dependencies should be audited
separately.

## 16. Troubleshooting

### Ports already occupied

Inspect listening processes:

```bash
lsof -nP -iTCP:8000-8005 -sTCP:LISTEN
```

Stop the corresponding laboratory using its
original launcher or Docker Compose.

Do not terminate unrelated processes.

### Incorrect Python environment

```bash
which python
python --version
python -m pip check
```

Activate the intended virtual environment.

### Docker connection failure

```bash
docker context ls
docker info
docker compose version
```

Verify that the intended container runtime
is running and selected.

### Unexpected execution mode

Inspect the resilience endpoint:

```bash
curl -sS http://127.0.0.1:8000/resilience
```

Confirm the actual mode and effective policy
before recording benchmark measurements.

### Failed benchmark requests

Inspect service health, fault settings,
container logs and resilience state.

A healthy health-check endpoint does not
guarantee successful business processing.

## 17. Reproducibility Limitations

- Dependencies are not fully locked.
- Container base image tags may change.
- Hardware and operating systems affect measurements.
- Random failure injection introduces variability.
- Closed-loop workloads differ from open-loop arrivals.
- Distributed metric snapshots are not atomic.
- Recovery measurements have window-level resolution.
- The laboratory is not a production deployment.
- Administrative endpoints are unauthenticated.

## 18. Supporting Evidence

- [Architecture](architecture.md)
- [Resilience design](resilience-design.md)
- [Request lifecycle](request-lifecycle.md)
- [Benchmark report](benchmarks.md)
- [Optimization design](optimization-design.md)
- [Recovery analysis](recovery-analysis.md)
- [Engineering case study](engineering-case-study.md)
- [Engineering quality](engineering-quality.md)
- [Security audit](security-audit.md)
