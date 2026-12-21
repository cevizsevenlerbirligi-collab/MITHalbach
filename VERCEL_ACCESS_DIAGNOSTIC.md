# Vercel Access Diagnostic

Status date: 2026-12-21

## CLI evidence

- Vercel CLI: 69.6.1, available through `npx.cmd`
- `vercel whoami`: logged out
- `vercel project ls`: no existing credentials/project list
- `vercel teams ls`: no existing credentials/team list
- `.vercel/project.json`: absent
- Browser/Vercel dashboard: not authenticated in this session
- Deployment history: unavailable

## Official login state

The official `vercel login` device flow was started. One active code was:

- URL: `https://vercel.com/oauth/device`
- Code: `[redacted one-time authentication code]`

This code is not an authentication secret. The owner must visit the URL and approve the login from the official Vercel interface. Do not share the code publicly or enter credentials into any unverified interface.

## Project hypotheses

| Hypothesis | Evidence |
|---|---|
| Project `[existing Vercel project]` exists | Unconfirmed; no dashboard/credential access |
| Project belongs to the intended account | Unconfirmed |
| Project is linked to the intended GitHub repository | Unconfirmed |
| Project has deployments | Unconfirmed |
| Project production branch is `main` | Historical import screen report only |
| Project uses Hobby | Historical import screen report only |
| Project is a temporary deployment | Unconfirmed |
| Existing production deployment would be affected | Unknown until project identity is confirmed |

## First-deployment and Preview safety

Official Vercel documentation states that the first deployment of a new project is Production, even if CLI targeting or branch settings suggest Preview. Vercel also states that non-production branch and CLI deployments become Preview after the project has an existing deployment.

Therefore:

- Do not create or deploy a guess-named project.
- Do not run `vercel deploy --prod`.
- Do not use `vercel deploy --temporary`, because it explicitly targets Production and creates an expiring temporary project.
- Do not change the production branch or existing environment variables before project identity is confirmed.

## Git integration diagnosis

GitHub/Vercel integration cannot be audited while logged out. No evidence of a Vercel GitHub App installation, repository authorization or integration expiry exists. GitHub repository access and Vercel integration are independent: GitHub 404 must be resolved by repository owner permissions; Vercel login must be resolved by project account access.
