# MITHalbach Deployment Root-Cause Report

Status date: 2026-12-21

## Account-correction update

The previous generic GitHub/Vercel diagnosis is superseded by owner-provided account facts:

- GitHub Copilot is now using `[authenticated GitHub account]`, a newly created/different account. The repository belongs to the user's original account `[original repository owner]`.
- Vercel login is restored as `[authenticated Vercel account]`.
- That Vercel account has Hobby plan access but currently reports **no projects** and **no deployments**.
- The historical `[existing Vercel project]` project was not found under this account.
- A complete local source copy is present, and the sprint is the most complete public/deployment candidate.

## Confirmed primary blocker

**BLOCKED BY OWNER ACTION: authenticated account state prevents source or hosting publication.**

There are two independent account-bound blockers:

1. The active GitHub CLI identity is `[authenticated GitHub account]`. The intended `[original repository owner]/MITHalbach` repository returns HTTP 404 from both:
   - unauthenticated public GitHub HTTP
   - unauthenticated GitHub REST
   - the active authenticated `gh api` and `git ls-remote` paths

   This is consistent with the repository being nonexistent, private, renamed, deleted, or inaccessible to the active account. The public owner profile exists, but the repository is not publicly visible. The evidence does not prove which private/inaccessible case applies.

2. Vercel CLI is installed and its official login flow is available, but no existing Vercel credentials or project link exist. Direct CLI and project listing commands report logged out/no project. This prevents project discovery and deployment.

## Secondary causes

- Git author name and email are unset. This is independent of account authentication and would block a repository commit; it does not cause the 404.
- The Git credential helper is configured non-interactively and points through the Copilot Git helper. Git therefore cannot prompt for alternate credentials; this does not itself prove the remote URL is wrong.
- The previously proposed project name `[existing Vercel project]` is unverified. No `.vercel/project.json`, project list, deployment history or project settings exist locally.
- GitHub and Vercel account identities are not proven to belong to the same person or team.
- The active GitHub account is not the intended owner, and the intended repository cannot be resolved through public or authenticated requests.

## Hypotheses eliminated

| Hypothesis | Result |
|---|---|
| DNS/network outage | Eliminated for repository identity: GitHub DNS and HTTPS endpoints respond normally; the API/HTML return 404 |
| Incorrect remote format | Not supported: HTTPS remote points to the correctly documented intended owner/name path and GitHub redirects normally to the repository page, then 404 |
| GitHub CLI not installed | Eliminated: `gh` is installed and authenticated |
| Vercel CLI missing | Eliminated: CLI 69.6.1 is available through `npx.cmd` |
| Local source absent | Eliminated: frontend, APIs and canonical engine are present in the sprint checkout |
| Sprint branch/HEAD unknown | Eliminated: branch and HEAD are independently verified |
| Protected worktree modified | Eliminated: protected primary worktree was read only |

## Hypotheses not eliminated

- The repository does not exist under that exact owner/name.
- The repository is private and the active account lacks access.
- The repository was renamed or transferred.
- GitHub organization/SSO or repository collaboration authorization is incomplete.
- Git credentials in browser/CLI belong to a different identity than the owner.
- The Vercel project exists but is invisible under the logged-out account or belongs to another team/account.
- Vercel-GitHub integration was never authorized or has expired.

## Symptom dependency

The 404 and logged-out Vercel state are independent account/configuration failures. They share no proven technical dependency. The GitHub repository could be fixed independently of Vercel, and Vercel temporary or logged-in deployment could also be investigated independently, but public source publication and GitHub integration still require repository access.

## Misleading historical explanation

“Vercel is logged out” is a symptom, not the project root cause. The actual Vercel state is: no CLI credentials, no project link, and no project access. The owner must authenticate and identify the intended project.

“GitHub repository unavailable” is a symptom, not the root cause. The exact private/nonexistent/renamed distinction cannot be made without owner-visible repository settings or the owner account’s authenticated response.
