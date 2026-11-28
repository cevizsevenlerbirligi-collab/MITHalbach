# MITHalbach Security Review: Local Platform

**Review date:** 2026-11-28  
**Branch:** \`virtual-lab-development\`  
**Reviewed commit:** \`760961ae9d4dc0cc4fabff86cb8e54ada1288714\`  
**Review type:** Static source review and security-boundary test design  
**Execution status:** GitHub Actions security and full-suite runs are queued. Windows end-to-end execution has not yet been performed. This is not a penetration-test certificate.

## 1. Scope

Reviewed:
- the new \`src/mithalbach/local_platform.py\` HTTP server, job queue, fixed input loading and result persistence;
- \`tests/test_local_platform.py\` adversarial boundary tests;
- the CLI entry point and package dependency declaration;
- the FEM process runner's command resolution and path handling;
- GitHub Actions workflow permissions and repository branch metadata.

The new web interface deliberately exposes only fixed-example preflight and analytic Halbach evaluation. It does not expose FEM subprocess execution, optimization, arbitrary configurations, raw measurement files or arbitrary filesystem paths.

## 2. Implemented controls

| Control | Implementation | Status |
|---|---|---|
| Network exposure | Hard-coded IPv4 bind to \`127.0.0.1\`; non-loopback bind rejected | CODED; CI pending |
| Host validation | Exact Host header match for loopback IP and selected port | CODED; CI pending |
| Cross-origin POST | Exact same-origin Origin required; no CORS headers | CODED; CI pending |
| Request size | JSON body limited to 8 KiB; Content-Length required | CODED; CI pending |
| Input allow-list | Two operation names and three bounded integer resolution fields | CODED; CI pending |
| Path containment | Fixed repository config paths; resolved input/result roots must remain inside repository | CODED; CI pending |
| Command execution | No subprocess or shell invocation in the web module | STATICALLY CONFIRMED |
| Job pressure | One worker and one queued job; in-memory job metadata bounded to 100 | CODED; CI pending |
| HTTP response | no-store, nosniff, no-referrer, restrictive CSP; HTTP/1.0 connection close | CODED; CI pending |
| Slow clients | Five-second socket timeout | CODED; CI pending |
| Result integrity | UUID filenames, exclusive temporary file, fsync and atomic replace; SHA-256 recorded | CODED; CI pending |
| Dependency monitoring | pip-audit workflow and weekly Dependabot configuration | CONFIGURED; CI pending |
| Static security scan | Bandit on the local HTTP boundary | CONFIGURED; CI pending |
| CI token scope | Existing workflow permissions reduced to contents: read | COMMITTED; workflow run pending |

## 3. Findings and residual risks

### R1 — No authentication inside loopback (accepted prototype limitation)

A loopback-only listener is not an authentication boundary. Other local processes, and potentially other users on the same machine, can connect to the port. Same-origin checks mitigate browser-based cross-site submission but do not authenticate local software.

**Disposition:** Accepted only while the service is bound to 127.0.0.1 and used on a trusted single-user computer. Do not tunnel, proxy or expose this port to a LAN or the internet. Any remote-access feature requires authentication, authorization, TLS, per-user isolation and a new threat-model review.

### R2 — No cancellation or restart recovery (known reliability gap)

A submitted job continues after the browser closes. Job metadata is in memory and is lost when the server exits. Completed result JSON files remain under \`results/platform-jobs/\`.

**Disposition:** Not a direct remote security vulnerability in this local-only scope. Cancellation, process cleanup, persistent job state and bounded artifact retention are required before long-running FEM jobs are added.

### R3 — GitHub branch protection is not enabled

The branch metadata reports \`protected: false\`. The rulesets API returned HTTP 403 with GitHub's message that rulesets require GitHub Pro for a private repository or a public repository. The branch-protection endpoint was also unavailable to the connected integration.

**Disposition:** Not repairable through the current connected GitHub capability/plan. Keep all changes on \`virtual-lab-development\`, never push to \`main\`, and manually review the branch head and CI before any future merge. Do not make the private research repository public merely to obtain branch protection.

### R4 — GitHub Actions use major-version tags

Existing workflows reference actions such as \`actions/checkout@v4\` and \`actions/setup-python@v5\`, not immutable commit SHAs.

**Disposition:** Dependabot is configured to monitor GitHub Actions updates. Immutable SHA pinning remains a supply-chain hardening improvement; it requires verifying each official action's current commit SHA rather than guessing.

### R5 — Result artifact retention is not yet bounded on disk

The in-memory job index is capped, but completed JSON artifacts persist across restarts and are not automatically pruned.

**Disposition:** Known storage-management gap. Do not automatically delete research outputs. Add an explicit archive/export and user-controlled cleanup policy before sustained use.

## 4. Existing FEM runner boundary

The FEM backend resolves executable names through \`shutil.which\`, constructs argument arrays and calls \`subprocess.run\` without \`shell=True\`. Case-relative input/output paths are checked against the resolved case directory. The local browser API does not expose this runner or allow a caller to choose executable names.

The CLI's FEM commands remain powerful local-user operations. They must not be exposed through the web API without a separate executable allow-list, stricter resource controls, process-tree cancellation and sandboxing.

## 5. Verification still required

1. GitHub security workflow: dependency audit, Bandit and complete unittest suite on the assessed commit.
2. Existing scientific CI: ensure the new module has not regressed numerical workflows.
3. Windows local test: install editable package, run focused and full unit tests, start the server, exercise both operations, stop with Ctrl+C.
4. Network check: confirm the listener is only on 127.0.0.1 and cannot be reached through the laptop's LAN address.
5. Manual review of generated JSON, SHA-256 and the \`results/platform-jobs/\` directory.
6. Re-review any finding from pip-audit, Bandit, CI or the Windows run before declaring the local-platform security gate passed.

## 6. Decision

The first platform slice has a deliberately narrow attack surface and several explicit defensive controls. Static review has not established a critical exploitable defect in the new HTTP boundary, but the security gate remains **PENDING** until the queued CI checks and Windows integration test pass.

This prototype is not safe for public hosting, shared-machine use or remote access. It is not a substitute for OS security, antivirus, firewall policy or a professional penetration test.
