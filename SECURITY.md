# Security Policy

## Project Status

RetryGuard is an experimental distributed systems
resilience laboratory.

It is not intended to be deployed directly as a
production security-hardened application.

## Supported Versions

| Version | Status |
|---|---|
| 0.1.x | Initial development and release series |

Security maintenance is provided on a best-effort
basis. No response-time guarantee is provided.

## Reporting a Vulnerability

Please use GitHub private vulnerability reporting
when that feature is enabled for this repository.

If private reporting is unavailable, request a
private communication channel without publicly
disclosing vulnerability details.

Include the following information where possible:

- Affected version or commit.
- Affected component.
- Vulnerability description.
- Reproduction steps.
- Potential impact.
- Suggested mitigation.

Do not include credentials, private keys or
unnecessary personal information.

## Operational Boundaries

The distributed laboratory exposes administrative
and fault-injection endpoints without authentication.

These endpoints are intended for controlled local
experimentation.

Do not expose the laboratory directly to untrusted
networks.

The supplied Docker Compose configuration binds
published service ports to localhost.

## Dependency Security

Runtime dependencies are separated from optional
benchmark visualization dependencies.

Automated dependency auditing is included in
the engineering quality workflow.

Dependency audit results depend on installed
versions and available vulnerability databases.

A successful audit does not establish complete
application or container security.

## Known Findings

See the [security audit](docs/security-audit.md)
for documented findings, mitigations and limitations.

## Responsible Disclosure

Please allow reasonable time for investigation
before publicly disclosing an unresolved issue.
