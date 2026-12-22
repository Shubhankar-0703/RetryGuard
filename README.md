# RetryGuard

**Distributed Systems Resilience Lab and Policy Optimization Engine**

[![CI](https://github.com/Shubhankar-0703/RetryGuard/actions/workflows/ci.yml/badge.svg)](https://github.com/Shubhankar-0703/RetryGuard/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.11%2B-blue)
![Tests](https://img.shields.io/badge/tests-454%20passed-brightgreen)
![Coverage](https://img.shields.io/badge/coverage-85.72%25-brightgreen)
![Docker](https://img.shields.io/badge/Docker-supported-2496ED)
![Version](https://img.shields.io/badge/version-0.1.0-blue)

RetryGuard is an experimental engineering platform for analyzing,
reproducing, and mitigating retry amplification in distributed
microservice architectures.

It combines graph-based dependency analysis, a live six-service
failure simulation laboratory, configurable resilience mechanisms,
automated policy optimization, and reproducible performance experiments.

## The Problem

Independently configured retries across multiple service layers
can amplify downstream traffic during failures.

A single client request can generate dozens of internal service
invocations, increasing latency, resource consumption, and pressure
on already degraded dependencies.

RetryGuard investigates three engineering questions:

1. How much traffic can nested retries generate?
2. Which dependencies have the largest failure blast radius?
3. Which resilience policies provide the best trade-off between
   availability, latency, and amplification?

## Experimental Highlights

| Metric | Result |
|---|---:|
| Full-outage amplification reduction | 97.65% |
| Full-outage retry reduction | 99.37% |
| Full-outage database invocation reduction | 99.42% |
| Slow database P95 latency reduction | 68.32% |
| Sustained recovery root requests | 636,300 |
| Policy candidates evaluated | 16 |
| Finalist validation trials | 100 |
| Docker comparative trials | 30 |
| Automated tests | 454 |
| Local combined test coverage | 85.72% |
| Remote CI jobs passed | 5/5 |

These results were measured under controlled experimental
conditions and do not constitute production guarantees.

## System Architecture

```mermaid
flowchart TD
    C[Client] --> G[Gateway :8000]
    G -->|2000 ms / 2 retries| O[Orders :8001]
    O -->|1500 ms / 2 retries| I[Inventory :8002]
    O -->|3000 ms / 2 retries| P[Payment :8003]
    I -->|1000 ms / 2 retries| D[Database :8004]
    P -->|1000 ms / 2 retries| D
    P -->|3000 ms / 2 retries| B[Bank API :8005]

    classDef app fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef leaf fill:#fef3c7,stroke:#d97706,color:#78350f
    classDef client fill:#f1f5f9,stroke:#64748b,color:#0f172a

    class G,O,I,P app
    class D,B leaf
    class C client
```

See the [complete architecture documentation](docs/architecture.md) for implementation details.

The laboratory models an e-commerce backend with six independently
running HTTP services.

| Service | Port | Dependencies |
|---|---:|---|
| Gateway | 8000 | Orders |
| Orders | 8001 | Inventory, Payment |
| Inventory | 8002 | Database |
| Payment | 8003 | Database, Bank API |
| Database | 8004 | None |
| Bank API | 8005 | None |

The database is a shared dependency of the inventory and payment
services, allowing RetryGuard to reproduce correlated downstream
failures and retry amplification.

## Core Capabilities

### Static Dependency Analysis

- YAML-based topology configuration.
- Directed acyclic graph construction.
- Dependency and reverse-dependency traversal.
- Failure blast radius analysis.
- Worst-case retry amplification estimation.
- Resilience policy recommendations.

### Distributed Failure Simulation

- Six independently running FastAPI services.
- Configurable probabilistic failure injection.
- Artificial downstream latency injection.
- Concurrent HTTP workloads.
- Per-service metrics collection.
- Baseline and protected execution modes.

### Resilience Mechanisms

- Exponential backoff and full jitter.
- Circuit breakers.
- Retry budgets.
- Deadline propagation.
- Configurable retry eligibility.

### Policy Optimization

- Automated configuration search.
- Constraint-based candidate evaluation.
- Multi-objective Pareto analysis.
- Repeated finalist validation.
- Sustained failure and recovery experiments.

## Retry Amplification Model

For a dependency edge with r configured retries, the maximum
number of attempts per logical call is r + 1.

Worst-case invocation counts are propagated through the
dependency graph in topological order.

Amplification is defined as total service invocations divided
by the number of root requests.

For 100 root requests:

| Execution model | Invocations | Amplification |
|---|---:|---:|
| No retries | 700 | 7x |
| Maximum one retry per edge | 3,500 | 35x |
| Maximum two retries per edge | 10,300 | 103x |

These are theoretical worst-case estimates. Observed runtime
amplification depends on failure placement, timeout behavior,
and resilience policy decisions.

## Benchmark Results

### Experimental Methodology

The Docker comparison evaluated five scenarios across baseline
and protected execution modes.

Each scenario used three trials per mode, with 100 root
requests and concurrency 10 per trial.

The comparison consisted of 30 trials and 3,000 root requests.

### Retry Amplification

![Retry amplification](assets/benchmarks/docker/amplification.png)

| Scenario | Baseline | Protected |
|---|---:|---:|
| Healthy | 7.00x | 7.00x |
| 10% database failure | 7.22x | 7.28x |
| 50% database failure | 9.23x | 9.54x |
| Complete database outage | 85.00x | 1.99x |
| Slow database | 85.00x | 2.84x |

The protected configuration reduced mean amplification
during a complete database outage by approximately 97.65%.

### Tail Latency

![P95 latency](assets/benchmarks/docker/p95_ms.png)

| Scenario | Baseline P95 | Protected P95 |
|---|---:|---:|
| 10% failure | 24.68 ms | 30.99 ms |
| 50% failure | 30.37 ms | 103.39 ms |
| Complete outage | 219.37 ms | 95.38 ms |
| Slow database | 6045.18 ms | 1914.84 ms |

### Retry Volume

![Retry volume](assets/benchmarks/docker/total_retries.png)

During a complete outage, mean retries per trial fell
from 5,000 to approximately 31.33.

### Availability

![Success rate](assets/benchmarks/docker/success_rate.png)

Both execution modes achieved 100% observed success under
healthy, 10% failure, and 50% failure scenarios.

Both modes achieved 0% success during complete outage and
slow database scenarios.

Protection reduced wasted work and failure latency.
It did not restore an unavailable dependency.

### Throughput Trade-offs

![Throughput](assets/benchmarks/docker/throughput.png)

Under 50% database failure, mean throughput decreased from
583.97 to 236.72 requests per second.

This demonstrates the overhead introduced by protection
under partial failure conditions.

Higher completion throughput during complete outages reflects
faster failure handling rather than successful transactions.

## Policy Optimization

The automated grid search evaluated 16 configurations,
of which 12 satisfied the search feasibility constraints.

Four finalists underwent 100 validation trials.

The recommended configuration was selected using measured
outage containment, partial-failure performance, and
automatic recovery behavior.

## Automatic Recovery

Six sustained experiments evaluated two finalist configurations
using a total of 636,300 root requests.

Both configurations recovered automatically in all three
of their respective experiments.

The recommended configuration demonstrated lower observed
recovery success-rate variability, while the alternative
achieved higher mean recovery availability.

The limited number of trials does not establish statistical
superiority.

## Quick Start

### Requirements

- Python 3.11 or later.
- Git.
- Docker and Docker Compose for containerized execution.

### Installation

Clone the repository:

    git clone https://github.com/Shubhankar-0703/RetryGuard.git
    cd RetryGuard

Repository access is required while the project is private.

Create an isolated Python environment:

    python3 -m venv .venv
    source .venv/bin/activate

Install RetryGuard:

    python -m pip install --upgrade pip
    python -m pip install -e .

Verify the installation:

    retryguard --help
    retryguard version

### Command-Line Interface

| Command | Purpose |
|---|---|
| validate | Validate distributed system configuration |
| analyze | Calculate worst-case retry amplification |
| blast-radius | Analyze potential service failure impact |
| rank | Rank services by potential failure impact |
| paths | Discover dependency paths |
| recommend | Generate resilience recommendations |
| optimize | Compare theoretical retry policies |
| version | Display installed version |

Use command-specific help to inspect available options:

    retryguard analyze --help
    retryguard blast-radius --help
    retryguard optimize --help

### Native Laboratory

Start all six services:

    python scripts/run_lab.py

In a separate terminal, check the gateway:

    curl http://127.0.0.1:8000/health
    curl http://127.0.0.1:8000/process

Inspect database metrics:

    curl http://127.0.0.1:8004/metrics

Stop the laboratory using Ctrl+C in the launcher terminal.

### Docker Laboratory

Stop native services before starting Docker to avoid
port conflicts.

Build and start the containerized laboratory:

    docker compose up -d --build --wait

Inspect running containers:

    docker compose ps

Verify the gateway:

    curl http://127.0.0.1:8000/health

Stop and remove the laboratory containers:

    docker compose down --remove-orphans

## Failure Injection

RetryGuard exposes controlled failure injection endpoints
for local distributed systems experiments.

Inject a complete database outage:

    curl -X POST http://127.0.0.1:8004/settings \
      -H "Content-Type: application/json" \
      -d '{"failure_probability":1.0,"latency_ms":0}'

Send a request through the gateway:

    curl http://127.0.0.1:8000/process

Inspect database metrics:

    curl http://127.0.0.1:8004/metrics

Restore normal database operation:

    curl -X POST http://127.0.0.1:8004/settings \
      -H "Content-Type: application/json" \
      -d '{"failure_probability":0.0,"latency_ms":0}'


### Technical Documentation

- [System Architecture](docs/architecture.md)
- [Resilience Engine Design](docs/resilience-design.md)
- [Protected Request Lifecycle](docs/request-lifecycle.md)

## Resilience Policy

RetryGuard supports two execution modes:

- **Baseline:** Conventional immediate retries.
- **Protected:** Configurable resilience mechanisms.

Start the native laboratory with the recommended policy:

    python scripts/run_policy.py --policy recommended

The recommended configuration is stored in
[configs/policies/recommended.yaml](configs/policies/recommended.yaml).

| Parameter | Recommended value |
|---|---:|
| Base backoff delay | 25 ms |
| Maximum backoff delay | 2,000 ms |
| Circuit breaker failure threshold | 15 |
| Circuit breaker recovery timeout | 0.5 seconds |
| Retry budget ratio | 1.0 |
| Retry budget capacity | 20 |
| Initial retry tokens | 5 |
| Request deadline | 1,900 ms |
| Minimum attempt duration | 50 ms |

This configuration was selected through experimental search,
finalist validation, and sustained recovery experiments.

It is optimized for the modeled workload and should not
be interpreted as a universal production policy.

## Benchmark Reproduction

With the laboratory running, execute a controlled
database outage benchmark:

    python scripts/benchmark.py \
      --requests 100 \
      --concurrency 10 \
      --failure-service database \
      --failure-probability 1.0 \
      --latency-ms 0

Inspect comparative benchmark options:

    python scripts/compare_benchmarks.py --help

Inspect recovery experiment options:

    python scripts/test_recovery.py --help

Historical experimental data is available under
[experiments](experiments).

Benchmark visualizations are available under
[assets/benchmarks](assets/benchmarks).

## Repository Structure

    RetryGuard/
    ├── retryguard/
    │   ├── lab/
    │   ├── resilience/
    │   ├── optimization/
    │   ├── config.py
    │   ├── graph.py
    │   ├── analyzer.py
    │   ├── amplification.py
    │   └── cli.py
    ├── configs/
    │   ├── services.yaml
    │   └── policies/
    ├── scripts/
    ├── tests/
    ├── experiments/
    ├── assets/
    │   └── benchmarks/
    ├── docs/
    ├── .github/
    │   └── workflows/
    ├── Dockerfile
    ├── compose.yaml
    ├── pyproject.toml
    └── README.md

## Engineering Quality

RetryGuard uses automated engineering quality gates covering:

- Python 3.11 and Python 3.12 compatibility.
- Ruff linting and formatting.
- Automated unit and integration testing.
- Statement and branch coverage.
- Docker baseline integration.
- Docker protected integration.
- Runtime dependency security auditing.

The first remote CI execution completed successfully
across all five jobs.

[View verified CI execution](https://github.com/Shubhankar-0703/RetryGuard/actions/runs/51044079947).

### Local Quality Checks

Install development and benchmark dependencies:

    python -m pip install -e ".[dev,benchmark]"

Verify dependency consistency:

    python -m pip check

Run linting and formatting checks:

    ruff check .
    ruff format --check .

Execute tests with coverage enforcement:

    python -m pytest tests/ \
      --cov=retryguard \
      --cov-branch \
      --cov-report=term-missing \
      --cov-fail-under=85

The recorded local validation achieved 454 passing tests
and 85.72% combined statement and branch coverage.

The test-count and coverage badges represent this
recorded validation snapshot.

See [Engineering Quality](docs/engineering-quality.md)
for additional validation details.

## Security

Runtime and benchmark dependencies are separated to
reduce unnecessary runtime exposure.

The runtime dependency security audit passed during
the verified remote CI execution.

A previously identified vulnerability in a benchmark
dependency remains documented in the security audit.

Runtime dependency isolation has been verified.
This does not constitute a comprehensive container
operating system vulnerability assessment.

See [Security Audit](docs/security-audit.md) for documented
findings, mitigations, and limitations.

The laboratory is intended for controlled local experimentation.

Do not expose unauthenticated failure injection and
metrics endpoints to untrusted networks.

## Limitations

- The laboratory models a fixed six-service architecture.
- Static dependency analysis assumes a directed acyclic graph.
- Benchmarks use controlled local workloads.
- Docker performance depends on the host environment.
- Closed-loop workloads do not represent every production
  traffic distribution.
- Docker comparative experiments use three trials per
  scenario and execution mode.
- Individual resilience mechanisms have not been isolated
  through a comprehensive ablation study.
- Retry budget exhaustion was not observed in the recorded
  comparative Docker experiments.
- Deadline propagation cannot guarantee cancellation
  of downstream work.
- Dependency versions are constrained but not fully locked.
- Runtime dependency auditing does not cover all operating
  system vulnerabilities.
- RetryGuard is not a production-ready service mesh or
  distributed traffic management platform.

## Roadmap

- [x] Static dependency and amplification analysis.
- [x] Distributed failure simulation laboratory.
- [x] Configurable resilience mechanisms.
- [x] Comparative performance benchmarking.
- [x] Automated policy optimization.
- [x] Pareto frontier analysis.
- [x] Sustained recovery validation.
- [x] Docker orchestration.
- [x] Automated CI quality gates.
- [ ] Expanded architecture documentation.
- [ ] Detailed engineering case study.
- [ ] Final publication and security review.
- [ ] Public v0.1.0 release.

---

RetryGuard is an experimental distributed systems engineering
project focused on failure containment, measurement,
reproducibility, and resilience trade-offs.

## Engineering Case Study

Read the [complete engineering case study](docs/engineering-case-study.md)
for the problem formulation, mathematical model, architectural decisions,
experimental investigation, optimization methodology, performance
trade-offs and engineering lessons.

## Reproduce the Experiments

The [complete reproducibility guide](docs/reproducibility.md)
describes environment setup, native and Docker execution,
controlled fault injection, comparative benchmarks,
policy optimization, sustained recovery and quality gates.

New reproduction experiments should be stored separately
from the original recorded experimental evidence.

## Repository Policies

| Document | Purpose |
|---|---|
| [License](LICENSE) | MIT licensing terms |
| [Contributing](CONTRIBUTING.md) | Development and contribution guidelines |
| [Security](SECURITY.md) | Vulnerability reporting and operational boundaries |
| [Changelog](CHANGELOG.md) | Version history and notable changes |
| [Code of Conduct](CODE_OF_CONDUCT.md) | Community participation standards |
