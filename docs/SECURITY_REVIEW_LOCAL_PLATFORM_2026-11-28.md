# MITHalbach Local Platform Security Review

**Review date:** 2026-11-28  
**Authorized branch:** `virtual-lab-development`  
**Security baseline assessed:** `a1a6723c242476e3cb4973a6809ea9157dfe5c21`  
**Hardening implementation:** `69d6548baa06b96d9c127da1dc5823607e300a7f`  
**Latest fully verified code/workflow baseline:** `7466b17aea7f52f4c7d9dcb558a0a1f2ceed081d`  
**Post-baseline startup-retention hardening:** `6da2780fb2ece5f5d68c349a145ad4f922ea1f6e` (CI not yet verified)  
**Data-integrity correction:** `b747e701149fdc29c36f246eb35c7a5653af4fd7`  
**Review type:** source review, dependency audit, static analysis and adversarial unit tests  
**Decision:** local-only prototype; no authorization for LAN, shared-host or public deployment.

## 1. Scope and evidence classes

Reviewed:
- `src/mithalbach/local_platform.py` and `tests/test_local_platform.py`;
- `src/mithalbach/fem_backend.py` and its regression tests;
- `pyproject.toml`, all GitHub Actions workflows and Dependabot configuration;
- local-platform usage/security documentation and project evidence boundaries.

This review separates:
1. **Dependency evidence:** pip-audit over runtime metadata and the declared build/runtime/optional dependency requirements.
2. **Static-code evidence:** Bandit scan of `src` and `scripts` at the configured medium-severity threshold.
3. **Automated behavior evidence:** unit and integration tests on GitHub-hosted runners.
4. **Manual source review:** inspection of the HTTP boundary, worker, file handling, FEM argument/path validation and workflow permissions.
5. **Not performed:** professional penetration test, fuzz campaign, host OS audit, Windows laptop execution, LAN packet capture, secret-scanning service or production deployment review.

A green result in one class does not replace another.

## 2. Confirmed CI evidence on commit a1a6723

Security workflow [#46175827783](https://github.com/[original repository owner]/MITHalbach/actions/runs/46175827783) completed successfully on Python 3.12:
- `pip check`: no broken requirements.
- `pip-audit . --strict`: no known vulnerabilities found in project runtime dependency metadata.
- `pip-audit --requirement audit-requirements.txt --strict`: no known vulnerabilities found across the declared build-system, runtime and optional dependency requirement set.
- Bandit scan of `src` and `scripts`: completed successfully at the configured threshold.
- `compileall`: passed.
- Complete test suite: **244 tests passed** in 23.361 seconds.
- Security evidence artifact: [mithalbach-security-audit-evidence, artifact 15274804956](https://github.com/[original repository owner]/MITHalbach/actions/runs/46175827783/artifacts/15274804956), SHA-256 `6f9ad9afe2d1761153e605d2f41811ceed005cc6082b7614cabbf4f3c0456793`, retention until 2026-12-12.

The above is a dated scan result, not a guarantee against newly disclosed vulnerabilities. The artifact is the machine-readable record; this review does not infer exact Bandit finding counts from a successful process exit.

## 3. Local HTTP attack surface

### Controls present before the second hardening pass

| Boundary | Implemented control |
|---|---|
| Network bind | Hard-coded IPv4 loopback `127.0.0.1`; non-loopback binds rejected |
| Host validation | Exact Host match including selected port |
| Browser cross-origin | POST requires exact same-origin Origin; no CORS response headers |
| Request size | Required Content-Length and 8 KiB upper bound |
| Request schema | Two allow-listed actions and three bounded integer resolution fields; booleans rejected as integers |
| File input | Fixed repository example configuration paths; resolved path containment |
| Process execution | No subprocess, shell, arbitrary executable or Python execution in the web module |
| Workload | One worker, one queued job, bounded in-memory job history |
| Response | `no-store`, `nosniff`, `no-referrer`, restrictive CSP for the UI |
| Socket handling | Five-second socket timeout; HTTP/1.0 connection close behavior |
| Result writing | Generated UUID names, temporary file, flush/fsync, atomic replace and SHA-256 |

### Additional defects found and hardened in commit 69d6548

1. **Ambiguous JSON object keys:** standard `json.loads` silently accepts duplicate keys and keeps the last value. Added a strict parser that rejects duplicate object keys.
2. **Non-standard numeric constants:** Python's JSON parser accepts NaN/Infinity by default. Added rejection for non-finite JSON constants.
3. **Declared body length mismatch:** the handler now verifies that the exact declared number of bytes was read before parsing.
4. **Unbounded result directory growth:** in-memory job history was bounded but generated JSON files could accumulate indefinitely across restarts. Added retention of at most 100 newest generated UUID JSON artifacts in the dedicated directory. Pruning excludes unrelated names and symlinks.
5. **Generated filename boundary:** the atomic result writer now independently validates the job identifier before constructing a path.
6. **Test side effects:** HTTP integration tests now use an isolated temporary result directory rather than writing into the repository's real result directory.
7. **Missing cross-platform CI:** added a Windows-hosted focused local-platform test job using the same pinned official actions.

These changes are verified by the later code commit b747e70: Linux security/full suite passed 253 tests, and the focused Windows suite passed 19 tests. The initial test failure and isolation correction are retained in [the local-platform test learning record](LEARNING_LOG_LOCAL_PLATFORM_TEST_ISOLATION_2026-11-28.md).

## 4. Residual risks and deployment restrictions

### R1 — Loopback is not authentication (accepted limitation)

Any local process able to connect to the port can attempt requests; a process can forge Host and Origin headers. Same-origin enforcement protects against common browser cross-origin submission patterns, not against local malware or another local user.

**Rule:** use only on a trusted single-user machine. Do not tunnel, proxy, port-forward or expose the service to LAN/internet. Do not change the bind address to `0.0.0.0`. Shared-machine use remains unsupported.

### R2 — Single-threaded HTTP server and local denial of service

The standard-library HTTP server handles requests serially. Socket timeouts and body limits bound individual request handling, but a local client can still temporarily occupy the request thread. There is no authentication or per-process rate limit.

**Rule:** this remains a local prototype. Do not treat it as a multi-user service. A future deployment design should use a hardened server stack, explicit rate limiting and an authenticated request model.

### R3 — Job lifecycle is not durable

Job metadata is memory-only. Closing the browser does not cancel a job. Shutdown signals the worker and waits up to five seconds; an active calculation can be interrupted if it outlives that window. Queued work may be discarded. Result retention is bounded, but no restart recovery or cancellation API exists.

**Rule:** keep jobs short and bounded. Do not add FEM, long Monte Carlo or optimizer jobs to the browser worker until cancellation, process isolation, checkpointing and restart semantics are designed and tested.

### R4 — Branch protection is unavailable

GitHub branch metadata reports `protected: false` for the development branch. Do not infer protection from workflow success.

**Rule:** make changes only on `virtual-lab-development`; never update `main`; inspect the branch and exact commit before any merge. Do not make the private repository public merely to obtain branch protection.

### R5 — Static and dependency scans have finite coverage

pip-audit detects known advisories for the dependency versions/resolution it audits. Bandit is a static analyzer with a configured severity threshold. Neither proves the absence of vulnerabilities. The workflow does not currently establish a full secret scan, fuzzing result, dynamic penetration test or OS hardening result.

**Rule:** preserve these limits in every security claim. Re-run audits after dependency or security-boundary changes and when advisories change.

## 5. FEM execution boundary

The browser API does not expose the FEM process runner. The FEM backend is a separate local CLI/library capability. Its argument construction, executable resolution, identifier validation, path containment and stale-output invalidation are covered by dedicated tests and prior actual solver workflows.

Do not expose FEM through the browser until a separate threat model addresses executable allow-listing, process-tree termination, CPU/RAM/disk quotas, output parsing, job cancellation and untrusted input handling.

## 6. Acceptance checklist

| Check | Current status |
|---|---|
| Dependency audit on a1a6723 | PASS |
| Bandit and compile checks on a1a6723 | PASS |
| Full 244-test suite on a1a6723 | PASS |
| Source-level HTTP/FEM boundary review | REVIEWED; residual risks recorded |
| Strict JSON, body-length and artifact-retention regression tests on b747e70 | PASS: Linux full suite and Windows focused suite |
| Windows-hosted local-platform test job on 7466b17 | PASS: 19 focused tests plus complete 253-test suite |
| Full scientific CI on 7466b17 | PASS for engine, independent volume, uncertainty, clean install, Linux/Windows benchmark and FEM smoke; repeated FEM refinement pending |
| Server-startup artifact-pruning regression on commit 6da2780 | CODED; CI NOT VERIFIED because GitHub jobs failed before runner assignment (runner_id=0, no steps/logs) |
| Actual Windows laptop local-platform test | NOT RUN |
| LAN exposure check on target laptop | NOT RUN |
| Independent professional penetration test | NOT PERFORMED |

## 7. Final security decision

The current design is appropriately narrow for a local-only analytic prototype, but it is **not production-secure** and has no authentication boundary against other local processes. The first full audit baseline passed dependency, static-analysis, compile and 244-test gates. The hardening pass addresses strict JSON parsing, exact body length, disk artifact retention, test isolation and Windows CI; these changes passed on 7466b17 with 253 Linux tests, 253 Windows tests and 19 focused Windows tests. A further scientific data-integrity pass prevents specimen mismatch and calibration/held-out ID overlap, also passing the 253-test suite. Repeated FEM refinement is still pending. A subsequent startup-retention improvement on commit `6da2780` is not promoted to PASS: its GitHub Actions jobs failed before any runner was assigned (`runner_id=0`, no steps or logs). The failure cause is not exposed by the available evidence. Target-laptop validation remains unrun.

No physical experiment, scientific model validity or experimental claim is established by this security review.


## 8. Cross-platform benchmark harness note

The benchmark harness was executed on Ubuntu and Windows hosted runners in [workflow #46178027628](https://github.com/[original repository owner]/MITHalbach/actions/runs/46178027628). It verified the authorized branch/commit guard, worktree-state recording and refusal to overwrite existing evidence. Windows hosted-runner pilot workloads completed, but the FEM case was skipped because the toolchain was absent. No target-laptop, thermal or power measurement is inferred.
