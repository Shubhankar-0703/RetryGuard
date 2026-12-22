# Changelog

Notable changes to RetryGuard are documented here.

The project follows semantic versioning for
published releases.

## [0.1.0] - 2026-12-22

### Added

- YAML-based distributed service configuration.
- Directed acyclic service dependency graph.
- Graph-based retry amplification analysis.
- Failure blast-radius analysis.
- Resilience policy recommendations.
- Six-service FastAPI distributed laboratory.
- Configurable failure and latency injection.
- Service-level runtime metrics.
- Baseline and protected execution modes.
- Exponential backoff and full jitter.
- Thread-safe circuit breakers.
- Generation-based circuit outcome validation.
- Token-based retry budgets.
- Distributed deadline propagation.
- Comparative benchmark framework.
- Benchmark visualization.
- Discrete resilience policy grid search.
- Multi-objective Pareto optimization.
- Extended finalist validation.
- Sustained recovery experiments.
- Recommended and alternative policy configurations.
- Docker and Docker Compose support.
- Automated integration smoke tests.
- GitHub Actions continuous integration.
- Runtime dependency security auditing.
- Reproducible benchmark report generation.
- Comprehensive technical documentation.
- Engineering case study.
- Reproducibility guide.
- Contribution and security policies.

### Engineering Quality

- 454 passing automated tests in the recorded
  local validation snapshot.
- 85.72% branch-inclusive package coverage.
- Python 3.11 and 3.12 CI configurations.
- Automated linting and formatting checks.
- Baseline and protected Docker integration checks.

### Experimental Results

- 97.65% reduction in observed complete-outage
  amplification in comparative Docker experiments.
- 99.37% reduction in observed outage retries.
- 68.32% reduction in slow-database P95 latency.
- 16 evaluated policy candidates.
- 100 extended finalist validation trials.
- Six sustained recovery experiments.

### Known Limitations

- Experimental local deployment.
- Unauthenticated administrative endpoints.
- Dependencies are not fully locked.
- Limited experimental repetitions.
- No production performance guarantees.
