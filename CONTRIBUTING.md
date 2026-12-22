# Contributing to RetryGuard

Thank you for your interest in RetryGuard.

RetryGuard is an experimental distributed systems
resilience laboratory focused on retry amplification,
failure containment and policy optimization.

## Development Setup

```bash
git clone https://github.com/Shubhankar-0703/RetryGuard.git
cd RetryGuard

python3.12 -m venv .venv
source .venv/bin/activate

python -m pip install --upgrade pip
python -m pip install -e ".[dev,benchmark,security]"
```

## Contribution Workflow

1. Create an issue describing the proposed change.
2. Fork the repository or create a development branch.
3. Implement a focused change.
4. Add or update automated tests.
5. Run the engineering quality gates.
6. Update relevant documentation.
7. Submit a pull request.

## Branch Naming

Suggested branch naming conventions:

- feature/description
- fix/description
- docs/description
- test/description
- engineering/description

## Engineering Standards

Contributions should prioritize:

- Correctness and reproducibility.
- Explicit configuration validation.
- Clear failure handling.
- Deterministic tests where practical.
- Readable and maintainable implementations.
- Evidence-based performance claims.
- Backward compatibility where appropriate.

## Quality Gates

```bash
python -m pip check

ruff check .
ruff format --check .

python -m pytest tests/ \
  --cov=retryguard \
  --cov-branch \
  --cov-report=term-missing \
  --cov-fail-under=85 \
  -q
```

Changes should preserve the configured minimum
package coverage threshold of 85%.

## Distributed Lab Changes

Changes affecting runtime behavior should be
validated in baseline and protected modes.

Docker integration tests should be executed
when container configuration or service behavior
is modified.

## Experimental Contributions

Performance-related contributions should document:

- Experimental environment.
- Workload configuration.
- Failure injection parameters.
- Number of repetitions.
- Measured results.
- Known limitations.

Do not overwrite original experimental evidence.

Store local reproduction experiments under:

    experiments/reproduction/

Do not present theoretical bounds as measured
performance or local experiments as production
guarantees.

## Pull Request Checklist

- [ ] Change is clearly described.
- [ ] Relevant automated tests are included.
- [ ] Existing tests pass.
- [ ] Ruff linting passes.
- [ ] Formatting checks pass.
- [ ] Documentation is updated.
- [ ] No credentials or secrets are included.
- [ ] Experimental claims are supported by evidence.

## Security Issues

Do not disclose sensitive vulnerabilities in public
issues. Follow the guidance in [SECURITY.md](SECURITY.md).

## License

Contributions are subject to the repository license.
