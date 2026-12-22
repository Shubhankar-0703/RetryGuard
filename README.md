# RetryGuard

### When retries become the problem instead of the solution.

[![CI](https://github.com/Shubhankar-0703/RetryGuard/actions/workflows/ci.yml/badge.svg)](https://github.com/Shubhankar-0703/RetryGuard/actions)
![Python](https://img.shields.io/badge/Python-3.11%2B-blue)
![Release](https://img.shields.io/badge/release-v0.1.0--alpha-orange)
![License](https://img.shields.io/badge/license-MIT-green)
![Docker](https://img.shields.io/badge/Docker-supported-blue)

RetryGuard is an open-source experimental laboratory for
understanding how software failures spread, how automatic
retries amplify traffic, and how resilience mechanisms
can contain failures.

It combines mathematical modeling, live microservices,
controlled fault injection, performance benchmarking,
and automated resilience policy optimization.

> **Project status:** Experimental alpha.
> RetryGuard is a research and engineering laboratory,
> not a production-ready traffic management platform.

[Explore the case study](docs/engineering-case-study.md) |
[Benchmark results](docs/benchmarks.md) |
[Reproduce the experiments](docs/reproducibility.md) |
[Download the alpha release](https://github.com/Shubhankar-0703/RetryGuard/releases/tag/v0.1.0)

---

## 1. Why does this project exist?

Imagine ordering something online.

You select a product, proceed to payment, and suddenly
the application displays:

> Something went wrong. Please try again.

You retry.

Now imagine thousands of customers experiencing the
same problem at the same time.

Behind the scenes, the application may also be
automatically retrying failed operations.

The order service retries.
The payment service retries.
The inventory service retries.

These additional requests can put even more pressure
on an already struggling system.

A temporary failure can become a much larger incident.

This phenomenon is known as a **retry storm**.

RetryGuard investigates a fundamental question:

**Can software contain failures without unnecessarily
overloading its dependencies or degrading performance
during normal operation?**

---

## 2. An illustrative case study

Consider an online shopping application consisting of
six interconnected software services.

When a customer places an order, multiple services
must communicate to complete the operation.

```mermaid
flowchart TD
    U[Customer] --> G[Gateway]
    G --> O[Orders]
    O --> I[Inventory]
    O --> P[Payment]
    I --> D[Database]
    P --> D
    P --> B[Bank API]

    style D fill:#dc2626,color:#fff,stroke:#991b1b
```

Now suppose the database becomes unavailable.

The inventory and payment services cannot complete
their work. Their failures propagate toward the
order service and gateway.

Automatic retries at multiple layers can multiply
the amount of work performed by the system.

RetryGuard recreates this situation in a controlled
six-service laboratory.

### What happened in the experiment?

During a complete database outage, 100 incoming
requests produced the following mean invocation counts:

| Measurement | Without protection | With protection |
|---|---:|---:|
| Incoming requests | 100 | 100 |
| Total service invocations | 8,500 | approximately 199 |
| Database invocations | 5,400 | approximately 31 |
| Successful customer requests | 0 | 0 |

The selected resilience policy reduced total service
invocations by approximately 98% in this scenario.

However, it did not restore the unavailable database
or successfully complete customer requests.

The benefit was **failure containment**, not restored
availability.

This shopping example is illustrative. The experiments
were conducted using synthetic services, not a real
shopping platform or financial payment system.

---

## 3. The important discovery: protection has a cost

Resilience mechanisms are not universally beneficial.

During complete database outages, the selected policy
substantially reduced unnecessary downstream traffic.

During partial database failures, the same policy
introduced additional latency and reduced throughput
without improving the observed success rate.

| Observation | Complete outage | 50% database failure |
|---|---|---|
| Request amplification | Substantially reduced | Slightly increased |
| Request latency | Faster failure | Approximately 3.4x higher P95 |
| Completion throughput | Faster failed completions | Approximately 59% lower |
| Success rate | 0% in both modes | 100% in both modes |

These results motivate the next research question:

**Which resilience mechanisms are effective under
which failure conditions, and what trade-offs do
they introduce?**

RetryGuard is designed to investigate these questions
rather than assume that enabling every protection
mechanism always improves a system.

---

## 4. How RetryGuard works

RetryGuard combines four configurable resilience
mechanisms.

| Mechanism | Plain-English explanation |
|---|---|
| Exponential backoff and jitter | Wait before retrying and avoid synchronized retries. |
| Circuit breaker | Temporarily stop contacting a repeatedly failing service. |
| Retry budget | Limit the amount of additional retry traffic. |
| Distributed deadline | Stop waiting when the available request time expires. |

```mermaid
flowchart TD
    A[Incoming request] --> B[Check remaining deadline]
    B --> C[Check circuit breaker]
    C --> D[Attempt downstream call]
    D --> E{Successful?}
    E -->|Yes| F[Return response]
    E -->|No| G{Retry permitted?}
    G -->|No| H[Return failure]
    G -->|Yes| I[Backoff and jitter]
    I --> B
```

This diagram is a conceptual overview rather than
an exact implementation sequence.

The mechanisms are implemented together in the
protected execution mode.

Their individual contributions have not yet been
established through a comprehensive ablation study.

Technical documentation:

- [Resilience design](docs/resilience-design.md)
- [Request lifecycle](docs/request-lifecycle.md)
- [System architecture](docs/architecture.md)

---

## 5. Mathematical foundations

RetryGuard represents service dependencies using
a directed acyclic graph.

Let:

- N(v) denote the theoretical number of invocations
  reaching service v.
- r(u,v) denote the maximum number of retries on
  the dependency from service u to service v.
- R denote the number of incoming root requests.

Under the maximum-attempt expansion model:

$$
N(v)=\sum_{u\in pred(v)}N(u)(1+r(u,v))
$$

The root service receives R invocations.

Total invocation amplification is defined as:

$$
A=\frac{\sum_{v\in V}N(v)}{R}
$$

For the six-service laboratory topology:

| Maximum retries per edge | Theoretical invocations for 100 root requests | Amplification |
|---|---:|---:|
| 0 | 700 | 7x |
| 1 | 3,500 | 35x |
| 2 | 10,300 | 103x |

The healthy topology produces seven service
invocations per root request because the database
is reached through two dependency paths.

The theoretical model expands every dependency
according to its maximum attempt count.

It does not predict that every runtime failure
will produce the maximum number of invocations.

Early failures, successful attempts, deadlines,
circuit breakers and other execution behavior
can reduce observed invocation counts.

The theoretical 103x result and the measured
85x outage result therefore represent different
quantities.

See the [architecture documentation](docs/architecture.md)
and [engineering case study](docs/engineering-case-study.md).

---

## 6. Experimental methodology

The initial comparative experiments were conducted
using a local Docker Compose deployment on an
Apple Silicon machine with Colima and QEMU.

| Experimental parameter | Value |
|---|---|
| Services | 6 |
| Execution modes | Baseline and protected |
| Failure scenarios | 5 |
| Trials per scenario per mode | 3 |
| Root requests per trial | 100 |
| Client concurrency | 10 |
| Total comparative trials | 30 |
| Total comparative root requests | 3,000 |
| Workload model | Closed-loop |

### Execution modes

**Baseline**

Immediate retries with configured per-attempt timeouts,
without the combined protected-mode mechanisms.

This is a deliberately simple reference policy,
not a representative benchmark of every production
retry implementation.

**Protected**

Exponential backoff, jitter, circuit breakers,
retry budgets and distributed deadlines using
the selected experimental configuration.

### Failure scenarios

| Scenario | Database failure probability | Injected latency |
|---|---:|---:|
| Healthy | 0% | 0 ms |
| Partial failure | 10% | 0 ms |
| Partial failure | 50% | 0 ms |
| Complete outage | 100% | 0 ms |
| Slow database | 0% | 1,200 ms |

---

## 7. Comparative benchmark results

All values below are means across three trials
per scenario and execution mode.

Values are rounded for readability.
They are descriptive observations, not statistically
established production performance guarantees.

### Success rate and invocation amplification

| Scenario | Success rate B / P | Amplification B / P |
|---|---:|---:|
| Healthy | 100% / 100% | 7.00x / 7.00x |
| 10% database failure | 100% / 100% | 7.22x / 7.28x |
| 50% database failure | 100% / 100% | 9.23x / 9.54x |
| Complete database outage | 0% / 0% | 85.00x / 1.99x |
| Slow database | 0% / 0% | 85.00x / 2.84x |

B = baseline. P = protected.

![Invocation amplification](assets/benchmarks/docker/amplification.png)

### Request latency and completion throughput

| Scenario | Baseline P95 | Protected P95 | Baseline req/s | Protected req/s |
|---|---:|---:|---:|---:|
| Healthy | 23 ms | 31 ms | 730 | 564 |
| 10% database failure | 25 ms | 31 ms | 723 | 669 |
| 50% database failure | 30 ms | 103 ms | 584 | 237 |
| Complete database outage | 219 ms | 95 ms | 54 | 745 |
| Slow database | 6,045 ms | 1,915 ms | 1.66 | 31.35 |

P95 values are means of per-trial 95th percentile
latencies, not pooled request-level percentiles.

Completion throughput includes both successful
and failed requests.

Goodput counts only successful requests.

Consequently, higher completion throughput during
a complete outage does not imply higher useful
application throughput.

![P95 latency](assets/benchmarks/docker/p95_ms.png)

![Completion throughput](assets/benchmarks/docker/throughput.png)

### Interpreting the slow-database result

During the slow-database scenario, both execution
modes recorded zero successful root requests.

Protected mode reduced observed P95 time-to-fail
from approximately 6.0 seconds to 1.9 seconds.

The selected policy has a configured request
deadline of 1,900 milliseconds.

The observed result is consistent with deadline
enforcement, but the deadline's independent
contribution has not been isolated experimentally.

This is faster failure containment, not an
improvement in successful request latency.

### Retry budget interpretation

No retry budget rejections were observed in the
recorded comparative Docker experiments.

Circuit breaker rejections were observed during
complete outages and slow-database scenarios.

These observations do not independently establish
the contribution of either mechanism.

### Complete experimental evidence

- [Detailed benchmark report](docs/benchmarks.md)
- [Baseline experimental summary](experiments/docker/comparative/baseline/all_summary.json)
- [Protected experimental summary](experiments/docker/comparative/protected/all_summary.json)
- [Selected policy](configs/policies/recommended.yaml)

---

## 8. Automated resilience policy optimization

Different resilience configurations can produce
different availability, latency and resource
consumption outcomes.

RetryGuard includes an experimental policy search
and multi-objective optimization workflow.

```mermaid
flowchart LR
    A[Policy search space] --> B[Candidate experiments]
    B --> C[Feasibility constraints]
    C --> D[Pareto analysis]
    D --> E[Finalist validation]
    E --> F[Recovery experiments]
    F --> G[Selected policy]
```

The recorded optimization workflow included:

- 16 candidate configurations.
- 12 candidates satisfying the screening constraints.
- 100 extended finalist validation trials.
- Sustained recovery experiments covering
  636,300 root requests.

These stages were conducted using the existing
laboratory environment.

They establish observations within the evaluated
test bed, not independent validation across
unseen production systems.

The selected policy should therefore be treated
as a laboratory-specific experimental configuration.

See:

- [Optimization methodology](docs/optimization-design.md)
- [Recovery analysis](docs/recovery-analysis.md)

---

## 9. Quick start

### Prerequisites

- Git
- Python 3.11 or 3.12
- Available local ports 8000 through 8005
- Docker and Docker Compose for containerized execution

### Clone and install

```bash
git clone https://github.com/Shubhankar-0703/RetryGuard.git
cd RetryGuard

python3.12 -m venv .venv
source .venv/bin/activate

python -m pip install --upgrade pip
python -m pip install -e ".[dev,benchmark,security]"

retryguard --help
```

The repository is public.

The complete laboratory requires the source repository,
including its configurations and experiment scripts.

### Explore static analysis

```bash
retryguard validate --help
retryguard analyze --help
retryguard blast-radius --help
retryguard recommend --help
retryguard optimize --help
```

### Run the native laboratory

Start baseline execution:

```bash
RETRYGUARD_MODE=baseline python scripts/run_lab.py
```

Keep the launcher running in a separate terminal.

Submit a request:

```bash
curl -sS http://127.0.0.1:8000/process
```

Inspect database metrics:

```bash
curl -sS http://127.0.0.1:8004/metrics
```

Stop the baseline launcher with Ctrl+C before
starting protected execution:

```bash
python scripts/run_policy.py --policy recommended
```

Inspect the effective resilience configuration:

```bash
curl -sS http://127.0.0.1:8000/resilience
```

### Run with Docker

Ensure the native laboratory is stopped.

```bash
docker compose config --quiet
docker build -t retryguard:0.1.0 .

RETRYGUARD_MODE=baseline \
  docker compose up -d --wait --wait-timeout 120
```

Run the integration smoke test:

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

python scripts/smoke_docker.py --mode protected
```

Stop the environment when finished:

```bash
docker compose down --remove-orphans
```

---

## 10. Try a controlled failure

With the local laboratory running, deliberately
make the synthetic database unavailable:

```bash
curl -sS -X POST \
  http://127.0.0.1:8004/settings \
  -H "Content-Type: application/json" \
  -d '{"failure_probability":1.0,"latency_ms":0}'
```

Submit a request:

```bash
curl -sS http://127.0.0.1:8000/process
```

Inspect the database metrics:

```bash
curl -sS http://127.0.0.1:8004/metrics
```

In protected mode, inspect resilience state:

```bash
curl -sS http://127.0.0.1:8000/resilience
```

Restore normal database behavior:

```bash
curl -sS -X POST \
  http://127.0.0.1:8004/settings \
  -H "Content-Type: application/json" \
  -d '{"failure_probability":0.0,"latency_ms":0}'
```

Open circuit breakers may require additional
time to recover after the failure is removed.

Only perform these experiments in the supplied
local laboratory.

---

## 11. Reproduce the experiments

With the baseline laboratory running:

```bash
python scripts/compare_benchmarks.py \
  --mode baseline \
  --requests 100 \
  --concurrency 10 \
  --trials 3 \
  --output-dir experiments/reproduction/docker
```

Stop baseline execution and start protected execution.

Run the equivalent protected experiment:

```bash
python scripts/compare_benchmarks.py \
  --mode protected \
  --requests 100 \
  --concurrency 10 \
  --trials 3 \
  --output-dir experiments/reproduction/docker
```

New experiments should be stored separately from
the original recorded evidence.

To regenerate the report from existing evidence:

```bash
python scripts/generate_benchmark_docs.py
```

This command does not rerun experiments.

See the complete
[reproducibility guide](docs/reproducibility.md)
for environment setup, optimization experiments,
recovery testing and troubleshooting.

---

## 12. Engineering implementation

### Technology stack

| Technology | Purpose |
|---|---|
| Python | Core implementation |
| FastAPI | Microservice interfaces |
| AsyncIO | Concurrent request execution |
| HTTPX | Asynchronous HTTP communication |
| NetworkX | Dependency graph analysis |
| PyYAML | Configuration management |
| Matplotlib | Experimental visualization |
| Docker Compose | Laboratory orchestration |
| Pytest | Automated testing |
| Ruff | Static analysis and formatting |
| GitHub Actions | Continuous integration |

### Repository structure

```text
RetryGuard/
├── retryguard/
│   ├── lab/
│   ├── resilience/
│   ├── optimization/
│   └── ...
├── configs/
├── scripts/
├── experiments/
├── assets/
├── tests/
├── docs/
├── Dockerfile
├── pyproject.toml
└── README.md
```

### Engineering quality

The recorded v0.1.0 validation snapshot includes:

- 454 passing automated tests.
- 85.72% package statement and branch coverage.
- Python compatibility checks.
- Docker integration smoke tests.
- Runtime dependency auditing.
- Non-root container execution.
- Automated CI quality gates.

These checks support implementation quality.
They do not establish scientific validity or
production reliability.

Run the quality checks:

```bash
python -m pip check

ruff check .
ruff format --check .

python -m pytest tests/ \
  --cov=retryguard \
  --cov-branch \
  --cov-report=term-missing \
  --cov-fail-under=85
```

See [Engineering Quality](docs/engineering-quality.md).

---

## 13. Scientific limitations

The current results should be interpreted within
the following experimental boundaries:

- Only three comparative trials per scenario and mode.
- No formal confidence intervals for comparative effects.
- A deliberately simple immediate-retry baseline.
- No comprehensive factorial ablation study.
- No independent attribution of mechanism effectiveness.
- No observed retry budget exhaustion in the comparative
  Docker experiments.
- Closed-loop workloads rather than independent
  open-loop request arrivals.
- Policy selection and validation within the same
  laboratory environment.
- No held-out topology or independent workload validation.
- Synthetic service behavior rather than real application
  transactions.
- Local hardware and container scheduling variability.
- Distributed metric snapshots are not atomic.
- Static analysis assumes an acyclic dependency graph.
- Deadline propagation cannot guarantee cancellation
  of all downstream work.

The experiments do not establish that the selected
policy is universally optimal.

Negative findings and performance trade-offs are
part of the experimental results.

---

## 14. Research roadmap

### Completed: v0.1.0 Alpha

- [x] Dependency graph analysis.
- [x] Theoretical retry amplification modeling.
- [x] Six-service distributed laboratory.
- [x] Configurable failure injection.
- [x] Resilience mechanisms.
- [x] Comparative benchmarking.
- [x] Automated policy search.
- [x] Pareto analysis.
- [x] Sustained recovery experiments.
- [x] Docker integration.
- [x] Automated CI quality gates.
- [x] Engineering case study.
- [x] Reproducibility documentation.
- [x] Public alpha release.

### Planned: scientific validation

- [ ] Independent mechanism switches.
- [ ] Full factorial ablation experiments.
- [ ] Stronger retry-policy baselines.
- [ ] Trial-level statistical analysis.
- [ ] Bootstrap confidence intervals.
- [ ] Pilot-based sample size planning.
- [ ] Open-loop workload generation.
- [ ] Correlated and bursty failure models.
- [ ] Held-out dependency topologies.
- [ ] Model-versus-measurement validation.
- [ ] Real-world configuration importers.
- [ ] Formal related-work review.
- [ ] Expanded research report.

### Longer-term engineering direction

- [ ] Reusable application resilience SDK.
- [ ] Standardized observability integration.
- [ ] Production security hardening.
- [ ] Multi-instance deployment experiments.
- [ ] Package distribution evaluation.

These are planned capabilities, not implemented
features of the current alpha release.

---

## 15. Project scope and related work

RetryGuard combines graph-based retry analysis,
live failure simulation, comparative experiments,
and automated resilience policy search.

Retry policies, circuit breakers, retry budgets,
and traffic management are established engineering
techniques.

This project does not claim to have invented
these mechanisms.

A comprehensive comparison with existing tools
and published research remains future work.

RetryGuard is an independent engineering project.
It is not affiliated with other tools, products,
or research systems using the same name.

---

## 16. Security and operational boundaries

RetryGuard is intended for controlled local
experimentation.

Administrative endpoints for failure injection,
metrics resets and resilience state management
are unauthenticated.

Do not expose the laboratory to untrusted networks.

Runtime and optional benchmark dependencies are
separated to reduce unnecessary runtime exposure.

The recorded runtime dependency audit passed.
A previously identified vulnerability in an
optional benchmark dependency remains documented.

Dependency versions are constrained but not
fully locked.

Runtime dependency auditing does not constitute
a comprehensive application or container operating
system security assessment.

See:

- [Security policy](SECURITY.md)
- [Security audit](docs/security-audit.md)

---

## 17. Documentation

| Document | Description |
|---|---|
| [Engineering case study](docs/engineering-case-study.md) | Complete project investigation |
| [Architecture](docs/architecture.md) | Service topology and design |
| [Resilience design](docs/resilience-design.md) | Protection mechanisms |
| [Request lifecycle](docs/request-lifecycle.md) | Request execution behavior |
| [Benchmark report](docs/benchmarks.md) | Recorded experimental results |
| [Optimization design](docs/optimization-design.md) | Policy search methodology |
| [Recovery analysis](docs/recovery-analysis.md) | Sustained recovery experiments |
| [Reproducibility guide](docs/reproducibility.md) | Experiment reproduction |
| [Engineering quality](docs/engineering-quality.md) | Testing and quality gates |
| [Security audit](docs/security-audit.md) | Security findings and limitations |

---

## 18. Contributing

Technical feedback, experimental criticism,
reproduction reports and contributions are welcome.

Areas of particular interest include:

- Distributed systems reliability.
- Experimental methodology.
- Retry amplification modeling.
- Workload generation.
- Statistical analysis.
- Resilience policy optimization.

See [CONTRIBUTING.md](CONTRIBUTING.md)
and [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

---

## 19. License

Released under the [MIT License](LICENSE).

See [CHANGELOG.md](CHANGELOG.md) for release history.

---

## Author

**Shubhankar Bhan**

RetryGuard is an ongoing investigation into how
distributed systems behave under failure.

**Built. Tested. Measured. Questioned.**
