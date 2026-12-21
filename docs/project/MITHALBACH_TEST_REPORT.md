# MITHalbach Test and Verification Report

Run date: 2026-12-21  
Repository: isolated sprint clone, branch `s12-platform-redesign-20261220`  
HEAD: `16a0f07ab6a29af4a5151052c95ab8fd0c4104a5` (working changes remain uncommitted)

## Full documented suite

| Item | Result |
|---|---|
| Command | `.\.venv\Scripts\python.exe -m unittest discover -s tests -v` |
| Interpreter | Python 3.12.10 |
| NumPy | 2.5.5 |
| mpmath | 1.4.1 |
| Tests run | 496 |
| Passed | 496 |
| Failed / errors / skipped | 0 / 0 / 0 |
| unittest-reported duration | 123.347 s |
| Command wall duration | 126.415 s |
| Exit code | 0 |

The static-asset tests are included in the 496-test discovery result. The final verbose output is retained outside the repository at:
`[local path]`.

## Web laboratory checks

- Nine focused public API/engine tests passed, including finite-prism engine parity, rotated geometry, surface/interior rejection, strict schema/framing/size limits, bounded optimizer work, and HTTP handler behavior.
- Two static web tests passed: internal fragment targets are unique/resolvable, referenced local assets exist, and the page points only at implemented field/Halbach routes with no preloaded demonstration values.
- `node --check public\app.js` passed. `vercel.json` and `config\regions.example.json` parsed as JSON. `git diff --check` and `python -m pip check` passed.
- Six-magnet, one-pass Halbach workload took 6.461 seconds locally in one measured run; this is not a Vercel runtime guarantee.
- No browser executable was available, so no rendered desktop/mobile inspection was performed. No Vercel build or external URL exists; external smoke checks remain not performed.

## Security tooling

- `pip-audit --local --skip-editable`: no known vulnerabilities in audited installed distributions; the editable project distribution was skipped.
- Bandit over `src/mithalbach` and `api`: 3 Low, 0 Medium, 0 High findings, all in existing FEM subprocess/local oversized-body drain code; none in the new public API handlers. Details and limits are in `MITHALBACH_SECURITY_AUDIT.md`.
- The frontend has no third-party package manifest or dependency tree; no npm audit target exists.

Software tests establish software behavior only. Numerical identity/parity checks, idealized FEM, benchmarks and physical experiments are distinct evidence levels. No physical experiment, full-system validation, hosted runtime test or external deployment verification has been performed.
