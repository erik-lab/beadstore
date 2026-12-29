# ADR-0003: One Render service serving API and frontend same-origin

- **Date:** recorded 2026-12-29; decided during MVP design
- **Status:** Accepted
- **Decided by:** Erik
- **Reconstructed** from `design/render-deployment-guide.md` and the root README.

## Context

A React frontend and a FastAPI backend have to be served to a user on the
public internet, on a hobby-scale budget, maintained by one part-time developer.

## Decision

A single Render Web Service. The backend serves the API under `/api/v1/*` and
the built frontend as static files from the same origin. In production
`VITE_API_BASE_URL` is the relative path `/api/v1`.

## Rejected

| Option | Why not |
|---|---|
| Separate frontend (static site) and backend services | Two services to deploy, two to keep from sleeping on the free tier, and a permanent CORS configuration that is a recurring source of confusing failures. |
| Frontend on a CDN (Vercel/Netlify), backend on Render | Adds a vendor and a second deploy pipeline for a two-user internal app. |
| A container image built and pushed manually | More control, more steps, more to go wrong at 11pm. |

## Consequences

Same-origin means no CORS in production, and the frontend inherits the
backend's auth context cleanly. Deployment is one push.

The cost is that local development does *not* match this: there, Vite and
uvicorn are separate processes on separate ports and CORS is real. That gap
has bitten before — the port defaults were wrong throughout the docs until
commit `384afd8`. Anything that behaves differently cross-origin will not show
up locally.

A single service also means the frontend cannot be deployed without
redeploying the backend, and vice versa.

## What would reverse this

Real traffic. The storefront API tier exists and is customer-adjacent; if it
ever carries public load, splitting the storefront onto its own service so a
traffic spike cannot take down Patti's back office would be the first move.
