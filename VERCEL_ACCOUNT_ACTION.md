# Vercel Account Action

Status date: 2026-12-21

## Verified state

- Vercel is logged in as `[authenticated Vercel account]`.
- Account plan: Hobby.
- No accessible projects were found.
- No deployments were found.
- No `.vercel/project.json` is linked.
- The historical project `[existing Vercel project]` is not visible under this account.
- Vercel recommends account 2FA, but enabling 2FA is optional account-owner security work and was not performed.

## Exact action

The owner must determine whether `[authenticated Vercel account]` is the intended Vercel account or whether the existing project belongs to another Vercel account/team.

If another account/team owns the project:

1. The owner should log in at `https://vercel.com` as that account/team.
2. Confirm that the `[existing Vercel project]` project is visible.
3. Confirm that it is linked to the intended GitHub repository and branch.
4. Do not change project settings or delete/recreate the project.
5. Grant the active Vercel session access to the project/team, if applicable.

If this is the intended account:

- There is no existing project, so an owner decision is required before creating any project.
- Do not create the project or deploy it automatically.
- First confirm whether creating a new Hobby project is explicitly authorized.
- A CLI or Git-connected first deployment would become Production under Vercel's documented first-deployment rule.
- Therefore explicit owner authorization is required before the first deployment.

Do not activate paid services or provide Vercel access tokens to the agent.
