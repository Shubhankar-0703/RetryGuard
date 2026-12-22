# RetryGuard Dependency Security Audit

## Finding SEC-001

- Advisory: CVE-2026-137940
- Package: Pillow
- Installed version: 13.0.0
- Dependency parent: Matplotlib
- Weakness: CWE-190
- Impact: Potential denial of service
- Status: Open
- Fixed version: Not reported by pip-audit

## Technical description

The reported vulnerability involves integer overflow
in Pillow ImageMath division and modulo operations.

Certain signed 32-bit integer operations may cause
a hardware exception and terminate the process.

## Exposure assessment

RetryGuard uses Matplotlib for benchmark visualization.

The intended application workflow generates charts
from numerical benchmark results and does not require
processing untrusted TIFF images.

Runtime exposure must be verified independently.

## Mitigation strategy

- Separate runtime and benchmark dependencies.
- Exclude unnecessary image-processing dependencies
  from runtime container images.
- Avoid processing untrusted images.
- Audit runtime and development environments separately.
- Do not suppress the vulnerability finding.
- Upgrade when a verified fixed version is available.

## Remediation status

The vulnerability remains unresolved until the affected
dependency is removed or upgraded to a verified safe
version.

## Audit limitations

Dependency auditing identifies known published
vulnerabilities and does not establish complete
application security.

## Isolated base installation audit

Date: 2026-12-22

Environment:
- Python 3.12
- RetryGuard 0.1.0
- Base application dependencies
- pip-audit

Observed results:
- No known vulnerabilities found in audited packages.
- No broken requirements found.
- Pillow is not installed.

The locally developed RetryGuard package was skipped
because it is not published on PyPI.

This confirms that Pillow is not required by the
audited base installation.

The benchmark environment finding remains open.
The existing Docker image requires independent
verification because its dependency versions may
differ from this fresh installation.

## Docker runtime isolation verification

Date: 2026-12-22

Image: retryguard:0.1.0

Observed result:
- Pillow is absent from the Docker runtime image.
- Baseline integration smoke tests passed.
- Protected integration smoke tests passed.

The benchmark environment vulnerability remains open.
Runtime dependency isolation has been verified.

This verification does not constitute a comprehensive
container operating system vulnerability assessment.
