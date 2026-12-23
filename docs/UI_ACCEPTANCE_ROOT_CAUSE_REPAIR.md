# Virtual Laboratory UI — Root Cause and Repair Record

## Scope

Repository: `cevizsevenlerbirligi-collab/MITHalbach`  
Target branch: `ui/final-virtual-laboratory-20261223`  
Reported failing snapshot: `e36b5cdd6157a1303af1adedd1b28d4f892b5e42`  
Repair implementation: `be808e531c9d6958976dbde8a8b68fbab7d9237d`  
Regression assertion correction: `007a7787339e9d4b6d4be604ddeb40f02d7bb1ce`

## Root cause established from Git objects

This was not a filename case mismatch, a `.gitignore` rule, or an uncommitted local-only file.

1. Commit `3cc0674501c4d83c63f756e6a9b9b80657a1f88c` (message: `Add integrated subsystem laboratory workspaces`) introduced:
   - `public/laboratory-suite.js`
   - `public/laboratory-suite.css`
   - the subsystem navigation and seven module sections in `public/index.html`.

2. Commit `b9aed3293b0fbbd6fc6337abd065e06e7257afdc` (message: `Test subsystem laboratory navigation and equation traces`) removed both assets and reverted the HTML changes. Its diff contains deletion of the two files, removes the stylesheet/script references, removes the subsystem menu, and removes the workspace sections. The smoke test did not provide equivalent runtime coverage of these modules.

3. The later report snapshot commit `e36b5cdd6157a1303af1adedd1b28d4f892b5e42` retained a workflow command that explicitly ran `node --check public/laboratory-suite.js`. This created a source-tree/workflow contract mismatch. The report's file list described the earlier implementation state, not the committed tree at its snapshot SHA.

4. `.gitignore` contains no rule that would ignore either public asset. The committed tree at `e36b5c...` contains neither file. The exact history therefore establishes an accidental committed deletion/reversion as the root cause.

## Repair

The intended implementation was recovered from the actual blobs in commit `3cc0674...`, rather than replaced with empty files or rewritten as a different architecture. The matching integrated HTML, JavaScript and CSS were restored. The static HTML/CSS/JS + Three.js + existing Python API architecture remains unchanged.

The repair commit `be808e5...` also:
- extends static checks to validate every root-relative script and stylesheet reference, CSS local `url(...)` assets, all laboratory section anchors and equation handler presence;
- extends Playwright checks to open subsystem navigation and execute the four equation-only calculators with known inputs and expected outputs;
- retains the existing WebGL2, Canvas fallback, geometry, X-Ray, Magnetic, Exploded, camera orbit/zoom/pan/reset and responsive viewport checks;
- waits for the local HTTP server before browser tests;
- changes screenshot artifact upload from warning to error when the expected screenshot directory is missing.

The first post-repair workflow run exposed a false-negative in the newly written static test: it searched for the phrase `not a BEM`, while the page's actual disclosure is `not a BEM solution`. This was a test assertion defect, not an application failure. Commit `007a778...` corrected the assertion to match the exact disclosure text. A subsequent full workflow run is required for acceptance.

## Preservation

No scientific Python engine, finite-prism field calculation, CMG electromagnetic solver, Halbach optimization algorithm, research dataset, `main` branch, or Production deployment was changed by this UI repair.
