# MITHalbach Deployment Task Ledger

Status date: 2026-12-21

| Task ID | Description | Status | Evidence | Remaining work |
|---|---|---|---|---|
| DEPLOY-001 | Identify active sprint checkout and protected primary worktree | VERIFIED COMPLETE | Fresh branch/HEAD/status captured; primary untouched | None |
| DEPLOY-002 | Inventory sprint diff and untracked files | VERIFIED COMPLETE | 10 tracked modifications and 52 untracked paths observed | Preserve without reset/clean |
| DEPLOY-003 | Verify recovery archive | VERIFIED COMPLETE | 62 entries readable in session archive | None |
| DEPLOY-004 | Independently verify full suite | VERIFIED COMPLETE | Final suite 496 tests passed in 123.347 s; 0 failures/errors/skips | None |
| DEPLOY-005 | Test static UI assets and API routes | VERIFIED COMPLETE | 2 targeted asset tests passed; 9 focused public API tests passed | Rendered browser check |
| DEPLOY-006 | Audit canonical-engine call path | VERIFIED COMPLETE | Field/Halbach handlers import and call `mithalbach.web_laboratory`, canonical engine modules | Hosted parity |
| DEPLOY-007 | Review security scanner findings | VERIFIED COMPLETE | Bandit findings classified; local body-drain exception narrowed | Hosted penetration/rate-limit checks |
| DEPLOY-008 | Review GitHub identity/repository | BLOCKED BY OWNER ACTION | Original-account GitHub device code `[redacted one-time authentication code]` awaiting browser approval; active Copilot account is `[authenticated GitHub account]`; exact repository 404s publicly/authenticated/Git remote | Owner completes login with `[original repository owner]` and confirms access |
| DEPLOY-009 | Review Vercel identity/project | BLOCKED BY OWNER ACTION | Vercel logged in as `[authenticated Vercel account]`, Hobby, but no projects/deployments or `[existing Vercel project]` found | Owner confirms whether this account owns the existing project or supplies access to the correct account/team |
| DEPLOY-010 | Deploy Preview | NOT STARTED | No authenticated project or public URL | Do not proceed until project/branch/WAF/plan is verified |
| DEPLOY-011 | External HTTPS/browser smoke test | NOT STARTED | No URL | Deploy then test externally |
| DEPLOY-012 | Local/deployed numerical parity | NOT STARTED | Local parity tests pass; deployed result absent | One representative field/Halbach payload |
| DEPLOY-013 | Physical validation | BLOCKED BY SCIENTIFIC VALIDATION | No measured magnet or machine data | Experimental protocol and real measurement data |
