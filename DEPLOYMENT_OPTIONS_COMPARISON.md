# MITHalbach Deployment Options Comparison

Status date: 2026-12-21

| Route | Current state | Suitability |
|---|---|---|
| Existing Vercel project with Git integration | Vercel account is accessible, but no project is listed in the available team | Preferred once the owner-designated project and safe Preview path are verified |
| Direct Vercel CLI deployment to the existing project | No accessible project is linked | Possible only after project/team access is confirmed |
| New Vercel project | No project creation authorized; first deployment may be Production | Do not create or deploy without explicit owner approval |
| GitHub Pages | Public source exists | Static hosting only; cannot execute the Python scientific backend |
| Local loopback server | Available from the source | Useful locally, but does not provide public HTTPS or teacher access |

## Decision

Use the existing owner-designated Vercel project if access can be confirmed. The current CLI session is authenticated, but its available team has no listed projects or deployments. Do not substitute a project or claim a Preview until project identity, history, and deployment behavior are verified.
