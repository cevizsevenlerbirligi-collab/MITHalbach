# Learning Record: Local Platform Test Isolation

**Date:** 2026-11-28  
**Affected code:** `src/mithalbach/local_platform.py`  
**Test:** `tests/test_local_platform.py::LocalPlatformHTTPTests.test_job_endpoint_returns_job_and_hides_filesystem_paths`  
**Failed revision:** `69d6548baa06b96d9c127da1dc5823607e300a7f`  
**Verified revision:** `d73d155df0f5a7d25bd6c15a48de8ca4c3d5d1b6` and later `b747e701149fdc29c36f246eb35c7a5653af4fd7`

## Observation

The first strict-JSON and result-retention hardening run failed the same job-completion integration test on Linux and Windows. The job was returned as `failed` where the test expected `completed`. The API intentionally redacts exception messages and returns only the exception class, and the original assertion did not print the sanitized payload, so the exact underlying exception was not captured in that failed run.

## Classification

**Supported diagnosis: test-fixture isolation inconsistency.** The test patched the result directory but did not patch the repository root used by the new path-containment checks. This left the test dependent on the real checkout path while intending to use a temporary output directory. This is a test-harness diagnosis, not proof of a production vulnerability.

## Correction

- Patch both `ROOT` and `RESULTS_DIR` to a single temporary directory tree for each HTTP integration test.
- Stop the worker and join the server before restoring patches and deleting the temporary directory.
- Include the sanitized response payload in the completion assertion so a future failure exposes the exception class without exposing internal paths.
- Keep production error responses redacted.

## Regression evidence

- [Local security audit #46176988151](https://github.com/[original repository owner]/MITHalbach/actions/runs/46176988151): Linux 249-test suite and Windows 19-test focused suite passed after fixture isolation correction.
- [Latest security audit #46177408930](https://github.com/[original repository owner]/MITHalbach/actions/runs/46177408930): Linux 253-test suite and Windows 19-test focused suite passed.

## Lesson and limits

Security hardening must test the exact path-containment and cleanup behavior in an isolated filesystem root. Do not remove a failing integration assertion merely to restore green CI. The first failed attempt is retained as evidence; the later pass supersedes it for the corrected fixture. The exact exception class from the first failed run remains unknown.
