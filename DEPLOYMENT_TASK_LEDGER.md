# MITHalbach Transfer and Deployment Ledger

Status date: 2026-12-21

| Task ID | Description | Status | Evidence | Remaining work |
|---|---|---|---|---|
| DEPLOY-001 | Inventory local sources and preserve original worktrees | VERIFIED COMPLETE | Three complete Git bundles and a 614-file source ZIP/manifest verified | None |
| DEPLOY-002 | Reconcile standard, sprint, and primary scientific sources | VERIFIED COMPLETE | Common history verified; six file conflicts reconciled | None |
| DEPLOY-003 | Verify integrated software | VERIFIED COMPLETE | Staging suite: 572 passed, 2 explicitly skipped; fresh clone: 572 passed, no skips | None |
| DEPLOY-004 | Publish and verify the new public GitHub repository | VERIFIED COMPLETE | Public URL, `main` default, 13 branches; fresh clone tree matches integration; no force-push | None |
| DEPLOY-005 | Inspect Vercel identity and project availability | VERIFIED COMPLETE | CLI authenticated; one available Hobby team; no projects/deployments listed | Identify or authorize access to the existing project |
| DEPLOY-006 | Deploy a Preview | BLOCKED ON PROJECT ACCESS | No accessible project, deployment history, or public URL | Verify existing project and safe Preview behavior |
| DEPLOY-007 | External HTTPS/browser smoke and numerical parity | NOT STARTED | No deployment URL | Perform after verified Preview deployment |
| DEPLOY-008 | Physical validation | REQUIRES EXPERIMENT | No qualifying measurement campaign was performed | Use the documented experimental protocol and traceable data |
