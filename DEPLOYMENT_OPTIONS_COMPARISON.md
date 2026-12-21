# MITHalbach Deployment Options Comparison

Status date: 2026-12-21

| Route | Authentication | Canonical Python backend | Free/public suitability | Reproducibility | Decision |
|---|---|---|---|---|---|
| Vercel existing project + Git integration | Owner Vercel and GitHub account | Supported Python Functions with static `public/` frontend | Existing Hobby project may be suitable; usage unknown | High, branch/commit traceable | Preferred, blocked by login/project/repository access |
| Vercel direct CLI deployment | Owner Vercel login | Supported with canonical engine; no GitHub dependency for initial upload | Preview/Production rules depend on project history | High in existing project | Secondary; blocked until login and project identity |
| Vercel temporary deployment | No account; claim link later | Framework build supported | Production, expires, requires claim | Low without account/repository | Not authorized; explicitly Production and expiring |
| Render public web service | Owner account + optional Git/public URL | Python web service supported | Public `onrender.com` URL may be available; free behavior and limits require current account verification | High if source is in Git or public URL | Alternative not actionable without account |
| Cloudflare Python Workers/Pages | Owner account | Python Workers supported | Public Workers/Pages URL may be available; account and runtime limits require verification | High | Alternative not actionable without account |
| Netlify serverless functions | Owner account | Functions support may vary by runtime; current Python framework setup is less direct | Public preview/site URL possible | Medium/high | Lower fit than Vercel/Render |
| GitHub Pages | GitHub account and repository | Static files only | Public static HTTPS | High | Not acceptable alone; no Python calculations |
| Local loopback server | None | Uses canonical engine | Public access not achieved | High locally | Not an external deployment |

## Chosen route

Vercel remains the smallest reliable route because the sprint already contains static and Python `/api` handlers in the project shape requested. It is not safe to deploy through an unverified project or create a guessed project.

No alternative account/authentication exists in this session. Therefore no alternative host can be entered without owner account authorization. GitHub Pages is not acceptable because it cannot execute the Python scientific backend. Temporary Vercel deployment is not acceptable because it targets Production and expires unless claimed.
