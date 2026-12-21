# GitHub Original-Account Action

Status date: 2026-12-21

## Exact action

Open the official GitHub device page:

`https://github.com/login/device`

Enter the one-time code:

`[redacted one-time authentication code]`

Complete the login as the original account that owns `[original repository owner]/MITHalbach`.

Do not enter passwords or tokens anywhere else.

## After approval

The agent will verify, without printing credentials:

1. `gh auth status --hostname github.com`
2. `/user` login identity
3. `gh repo view [original repository owner]/MITHalbach`
4. repository visibility and collaborator/write permission
5. live branches and branch protection
6. author name/email remain untouched unless the owner supplies them

If the original repository is private or renamed/transferred, the owner must grant repository access or provide the exact canonical repository. The agent must not substitute the private similarly named `[authenticated GitHub account]/unrelated similarly named private repository`.
