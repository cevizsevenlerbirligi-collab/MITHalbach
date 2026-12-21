# MITHalbach Publication and Hosting Status

Status date: 2026-12-21

## Updated diagnosis

The GitHub repository transfer is no longer blocked. At the user's direction, the verified local integration was published as a new public repository in the currently authenticated GitHub account. The repository is available at https://github.com/cevizsevenlerbirligi-collab/MITHalbach, with `main` as its default branch.

Vercel authentication is also available. Fresh CLI inspection found one accessible Hobby team but no projects or deployments in that team. The remaining hosting issue is therefore project discovery/access or project linkage, not a missing Vercel login.

## Current state

- Integrated source is published; the source histories and local changes are preserved in Git.
- The combined local test suite passed 572 tests with 2 explicitly skipped.
- The requested existing Vercel project is not visible in the accessible team.
- No Vercel settings were changed; no deployment URL or external smoke test exists.
- No source has been experimentally validated as part of this transfer.

## Safe next action

The project owner must identify the Vercel team/account where the existing project is visible or grant the current Vercel session access to it. Confirm the project's linked GitHub repository and prior deployment history before using it. Do not create a substitute project or make a first Production deployment without explicit authorization; do not activate paid services.

Once an existing project and safe Preview path are verified, deploy from the verified `main` source, run independent HTTPS and calculation checks, and compare the deployed finite-magnet and Halbach results against local outputs.
