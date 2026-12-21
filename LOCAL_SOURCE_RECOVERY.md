# MITHalbach Local Source Recovery

Status date: 2026-12-21

## Candidates and contributions

| Candidate | Verified role | Unique contribution retained |
|---|---|---|
| Standard checkout | Clean original-style scientific base with a 289-test baseline | Common project history and the `main` ancestry |
| Protected primary worktree | Separate scientific working copy; left unchanged | Canonical geometry, inverse design, simulation engine, linear fitting, EIV, and related research documentation |
| Isolated sprint checkout | Deployment-rich working copy with local changes and untracked files | Public web laboratory, bounded APIs, Vercel configuration, deployment documentation, and sprint updates |
| Backup verification copy | Partial scientific recovery copy | Additional recovery evidence; not selected as the sole source |
| Similarly named private repository | Separate project | Excluded from this integration |

## Selection and reconciliation

No single checkout contained all valuable work. The integrated source combines the standard scientific history, the sprint's public web/API implementation, and the protected primary worktree's scientific additions. The source histories share the verified base commit `5520237f3918415467308470e1338df24cfd990c`.

The six overlapping-file conflicts were resolved by retaining both API contracts, geometry/interaction endpoints, gradient functionality, bounded request handling, both test sets, and the distinct roadmap records. An inverse-design test fixture was updated to use the current explicit rotor and magnetization phase fields.

The original source directories were not modified. Their uncommitted changes were captured in the integrated source tree. Personal machine paths, account identifiers, and transient authentication data were removed from the public-facing documentation.

## Backups and verification

Source-only archive and manifest: `mithalbach-source-backup-current.zip` and `mithalbach-source-backup-current-manifest.json`. The ZIP passed its integrity check; all 614 archived files matched the manifest hashes and sizes.

Complete Git history bundles: `mithalbach-standard.bundle`, `mithalbach-primary.bundle`, and `mithalbach-sprint.bundle`. All three bundles verified as complete and readable. Backups are outside the repository in the session artifacts directory.

The four imported numerical-study JSON artifacts retain their explicit `NOT_YET_REVIEWED` evidence labels. Their recorded runner, solver, builder, and case hashes were matched to tracked repository files; this establishes provenance identity, not independent scientific review.

## Software and scientific evidence

The integrated full suite passed: 572 tests, 0 failures, 0 errors, 2 explicitly skipped, in 103.922 seconds using Python 3.12.10. This establishes software behavior only.

An independent public clone matched the approved Git tree, installed `.[verification]` in a fresh Python 3.12.10 virtual environment, and passed all 572 tests with no skips in 102.937 seconds.

The project distinguishes analytical calculations, numerical cross-checks, synthetic workflows, FEM evidence, and experiments. No new physical measurement or experimental validation was produced during source recovery.
