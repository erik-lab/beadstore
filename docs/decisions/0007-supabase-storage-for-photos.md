# ADR-0007: Supabase Storage for product photos

- **Date:** recorded 2026-12-29; decided when photos were built
- **Status:** Accepted
- **Decided by:** Erik
- **Reconstructed** from `design/product-images.md`, which already records the
  full comparison.

## Context

Render's web-service filesystem is ephemeral — anything written to disk is
gone on the next deploy. Photos could not simply be saved next to the app.

## Decision

Supabase Storage, through an S3-compatible endpoint, behind an `ObjectStore`
adapter (`app/core/storage.py`) with `put`/`get`/`delete`/`exists`/`public_url`.
Two implementations: `LocalObjectStore` for development, `S3ObjectStore` for
everything else.

## Rejected

| Option | Why not |
|---|---|
| Render ephemeral disk | Non-starter. Photos vanish on every deploy. |
| Render Persistent Disk | Works, but pins the service to one instance and disables zero-downtime deploys. A bad trade for photos. |
| Postgres `bytea`, or data URLs as the avatars use | Supabase's free database is 500MB; ~500 products × 2 photos eats most of it and bloats every backup. |
| Cloudflare R2 / S3 | Fine, but a new vendor and another billing relationship for no gain. |

Supabase Storage won because it was already in the stack, the free tier is
1GB, it is S3-compatible, and it behaves identically from localhost and
Render.

## Consequences

The adapter means tests and local development need no credentials.

It also created a failure mode with **no symptom**: local storage on Render
accepts an upload, serves the photo back, and looks entirely correct — then
loses every file on the next deploy. This went unnoticed for days on this
project. `get_object_store` now refuses local storage when it looks deployed
(`RENDER` set, or `ENV` anything but local/test), which is the guard that
turns a silent data-loss bug into a startup error.

## What would reverse this

Outgrowing the 1GB free tier, or needing image transforms Supabase does not
offer. The adapter makes the swap cheap — that is most of why it exists.
