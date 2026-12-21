# MITHALBACH Research Bibliography

No new scientific claim is accepted unless DOI/URL, method, result and applicability are recorded. Platform documentation below is operational guidance, not scientific evidence.

## 2026-12-20 audit outcome

No new scientific source was added during the formula-module work. Wind, PMSG, MPPT and thermal equations are explicitly limited to idealized formula/software identities and do not supply source-backed device parameters or validation. The existing CMG citation remains a geometry/kinematics context only; source geometry, magnetization pattern and phase are unresolved. The teacher-facing interface and bounded calculation endpoints are now implemented locally; their source/evidence boundary and deployment blockers are recorded in `MITHALBACH_WEB_ARCHITECTURE.md` and `MITHALBACH_DEPLOYMENT_READINESS.md`.

## Platform documentation consulted (2026-12-20)
- Vercel, [Python runtime](https://vercel.com/docs/functions/runtimes/python): Python 3.12 runtime, project dependencies and function packaging behavior.
- Vercel, [Python functions in `/api`](https://vercel.com/docs/functions/runtimes/python/api-directory): file-based Python route behavior.
- Vercel, [Deployment environments](https://vercel.com/docs/deployments/environments): first deployment Production behavior and existing-project Preview deployments.
- Vercel, [Function limits](https://vercel.com/docs/functions/limitations) and [usage/pricing](https://vercel.com/docs/functions/usage-and-pricing): function limits, resource accounting and plan-dependent behavior.
- Vercel, [Project configuration](https://vercel.com/docs/project-configuration/vercel-json): supported project/function configuration.
- Vercel, [Hobby plan](https://vercel.com/docs/plans/hobby): published usage allowances and service pause behavior.
- Vercel, [WAF rate limiting](https://vercel.com/docs/vercel-firewall/vercel-waf/rate-limiting): plan availability and rule behavior.

Applicability is limited to current platform behavior; account plan, project settings and actual deployment have not been independently observed.

## Existing in-repository reference
- Javanmardi, M. H.; Rahideh, A. (2024). "An analytical fast field solver for surface permanent magnet co-axial magnetic gears." IET Electric Power Applications, 18(8), 859-871. DOI: `10.1049/elp2.12438`.
- Status: benchmark geometry and 2D CMG context exist. Magnetization pattern and absolute phases remain unresolved; no gear-level experimental or 3D numerical claim.

## Required bibliography tracks
1. Permanent-magnet prism and demagnetization methods.
2. Halbach arrays and variable-angle optimization.
3. Coaxial magnetic gears and Maxwell stress torque.
4. HAWT aerodynamics and BEM validation.
5. PMSG dq models and power-electronic converters.
6. Lumped thermal networks and temperature-dependent magnet properties.
7. Uncertainty propagation and experimental metrology.
