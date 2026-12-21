# MITHalbach Deployment Verification

Status date: 2026-12-21
Public deployment: NOT COMPLETE
Public URL: none
Deployment type: none
Deployment timestamp: none

## External acceptance checks

| Check | Status |
|---|---|
| Real HTTPS URL | NOT VERIFIED |
| Homepage load | NOT VERIFIED |
| Static assets | Local asset test passed; hosted assets not verified |
| Navigation | Local fragment/navigation test passed; hosted navigation not verified |
| Field API | Local handler tests passed; hosted API not verified |
| Halbach API | Local handler tests passed; hosted API not verified |
| Invalid input handling | Local tests passed; hosted behavior not verified |
| Local/deployed numerical parity | NOT POSSIBLE WITHOUT A DEPLOYMENT |
| Mobile browser | NOT VERIFIED |
| Refresh/deep links | NOT VERIFIED |
| Browser outside the developer machine | NOT VERIFIED |
| Serverless logs | NOT AVAILABLE |
| WAF/rate limit | NOT CONFIGURED OR VERIFIED |

No URL or external result is fabricated. Local calculation success is not acceptance evidence for public deployment.

## Numerical parity

No deployed output exists. The test suite already compares the public field contract to the canonical `mithalbach.multimagnet.field` implementation and the public Halbach contract to canonical ring/evaluation/search functions. The deployed comparison will use the same normalized payload and record:

- exact input JSON
- local result
- deployed result
- absolute difference
- relative difference
- tolerance
- pass/fail

This record remains pending a real public or authenticated Preview endpoint.

## Final local verification

- Full suite: 496 tests in 123.347 s; 0 failures, 0 errors, 0 skips.
- Public library/handler tests: 9 passed in discovery mode.
- Local loopback platform tests: 22 passed in discovery mode.
- Static UI navigation/assets: 2 passed.
- `node --check public\app.js`: passed.
- `git diff --check`: passed.
- `python -m pip check`: passed.
- `pip-audit --local --skip-editable`: no known vulnerabilities in audited distributions.
- Bandit: 2 Low findings remain in the existing FEM subprocess boundary; B110 in local oversized-body draining was removed by narrowing the exception handling.
