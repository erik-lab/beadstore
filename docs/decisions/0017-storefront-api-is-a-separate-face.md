# ADR-0017: The storefront API is a separate face, not a filtered view

- **Date:** recorded 2026-12-29; decided across commits `542bc1c` and `7df83a2`
- **Status:** Accepted
- **Decided by:** Erik, following `design/api-tiers-work-plan.md`
- All four phases of that plan are done.

## Context

The back office API serves Patti through a Supabase JWT. A storefront or an
Etsy integration needs some of the same data, but is a different caller with
different trust.

## Decision

Three distinct faces with distinct auth and distinct schemas.

- **API-key auth** (`get_api_client`, parallel to `get_current_user`), with an
  `ApiClient` table carrying a `kind` of internal / storefront / etsy. Keys
  are hashed, shown once at creation, and `require_api_client_kind()` scopes
  an endpoint to one face.
- **`StorefrontListingRead` is a genuinely separate schema**, not a filtered
  `CatalogListingRead`.
- **Price and product are always resolved server-side from the listing.** A
  storefront key can say *what* and *how many*, never *what it costs*.

Business logic moved out of routers into `services/` first, so a second router
with different auth could reuse it without duplicating behaviour.

## Rejected

| Option | Why not |
|---|---|
| One schema, fields filtered by caller | A staff-only field added later leaks out by **omission** — the failure is silent and the reviewer has to remember. A separate schema fails closed: a new field is absent until someone adds it deliberately. |
| Reuse Supabase JWTs for machine callers | JWTs are tied to a human account. A machine integration needs a credential that can be revoked without disabling a person. |
| Trust the price from the request | A storefront that can name its own price is a storefront that can be made to sell at zero. |
| Build it when a real storefront exists | Phases 2–3 were in fact deliberately deferred at first for exactly this reason, then built once the Etsy direction was clear. |

## Consequences

Two schemas describing overlapping data must both be maintained. That
duplication is the price of the fail-closed property, and it is worth it.

The API-key infrastructure existed before any endpoint used it — only
`/api-access/whoami` did, as a way for a future integration to test its key.
Scaffolding ahead of need, like
[ADR-0018](0018-scaffolding-ahead-of-need.md).

## What would reverse this

Nothing. If a real storefront arrives, this is the shape it plugs into.
