# ADR-0018: Build scaffolding ahead of need when retrofitting would be worse

- **Date:** recorded 2026-12-29; a pattern applied several times
- **Status:** Accepted — a standing principle, used sparingly
- **Decided by:** Erik

## Context

This project generally resists building what is not needed — see the deferred
features list, and [ADR-0009](0009-avoid-heavy-dependencies.md). But three
things were built before anything used them, and the reasoning was the same
each time.

## Decision

Build ahead of need **only** when the thing gets materially harder to add once
real data accumulates. Specifically:

- **`shops` table** (`bd9132d`) — a minimal model and migration seeding
  exactly one row. Nothing references it. It is an anchor for an eventual
  tenant-scoping migration, not multi-tenancy.
- **Audit log** (`8add2e9`) — built "while we wait on Patti's inventory
  review", explicitly because it *"gets harder to retrofit the longer real
  data accumulates."* An audit log added later has no history before the day
  it was added.
- **API-key auth** (`542bc1c`) — the identity table and auth dependency built
  before any endpoint needed them, so the storefront routers could be added
  without also inventing an auth model under deadline.

## Rejected

| Option | Why not |
|---|---|
| Build all of it when needed | For the audit log this loses history permanently — the one thing it exists to provide. For tenant scoping it means a migration across a populated database rather than an empty one. |
| Build the full feature now (real multi-tenancy, full RBAC) | That *is* speculative building, and it is not what this is. The shops table is one row and no references. The line is between an anchor and an implementation. |
| Skip the audit log entirely | Two users who trust each other, but the log answers "when did this quantity change and to what" — a question about mistakes, not about blame. |

## Consequences

A reader encountering the `shops` table will find nothing using it and may
assume it is dead code. It is labelled in its commit and now here.

The audit log is populated automatically through a SQLAlchemy `before_flush`
listener rather than manual calls in every router, so any model mixing in
`AuditMixin` is covered with no per-route wiring. That design choice is what
makes it cheap enough to justify building early — there is no ongoing cost to
remembering it.

Building it also surfaced a latent bug: `AuditMixin`'s `created_by` /
`updated_by` columns existed but nothing ever set them.

## What would reverse this

Nothing general. The test for each new case is the same: does this get
*harder* later, or merely *later*? Only the first justifies building now.
