# MITHalbach Test and Verification Report

Run date: 2026-12-21  
Repository: public GitHub repository, branch `main`  
Revision tested: `47808f223cea5e4e595e1f7e5d0ffe4d322285d7`

## Independent clean-clone verification

| Item | Result |
|---|---|
| Clone | Fresh clone from the public GitHub repository |
| Tree comparison | Git tree matched the approved integration tree exactly |
| Environment | New Python 3.12.10 virtual environment |
| Install command | `python -m pip install ".[verification]"` |
| Test command | `python -m unittest discover` |
| Tests run | 572 |
| Passed | 572 |
| Failed / errors / skipped | 0 / 0 / 0 |
| unittest-reported duration | 157.116 s |
| Exit code | 0 |

The verification environment installed the declared NumPy and optional `mpmath` dependencies. No original source checkout was used as the test working tree. A prior staging run reported two skips; these correspond to the two optional high-precision Newell tests guarded by `mpmath`. With the `verification` extra installed in this clean clone, both ran and passed.

## Transfer integrity

- The public `main` branch contains the integrated finite-magnet, Halbach, scientific, and web-laboratory source.
- The clean clone's Git tree matches the approved integrated source tree; no required tracked file differed.
- Source-only ZIP/manifest verification matched all 614 file hashes and sizes.
- Standard, primary, and sprint Git bundles all verified as complete and readable.
- Numerical-study artifacts retain their explicit `NOT_YET_REVIEWED` evidence labels; source hashes match tracked repository files.

## Deployment and science

No Vercel project was visible in the authenticated team; no settings were changed and no deployment URL exists. Hosted runtime, external browser checks, and deployed/local numerical parity were not performed.

The test suite verifies software behavior. It does not establish physical accuracy or experimental validation. No physical experiment or complete system validation was performed during transfer.
