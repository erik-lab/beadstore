# ADR-0002: Supabase Auth with a single role, no permission model

- **Date:** recorded 2026-12-29; decided during MVP design
- **Status:** Accepted
- **Decided by:** Erik and Patti, at design approval
- **Reconstructed** from `design/mvp-technical-design.md` §2 and §10.

## Context

The app has two users: Patti (shop owner) and Erik (developer). It is internal
— there is no customer-facing surface. Authentication still has to exist,
because the app is reachable on the public internet.

## Decision

Supabase Auth, individually created accounts for each person, JWT verified by
the backend on every request. One role: authenticated. No role distinction
anywhere in the UI or API. No shared credentials.

## Rejected

| Option | Why not |
|---|---|
| Role-based permissions (owner / staff / read-only) | Two users who trust each other completely. Every permission check would be code with no behaviour to protect, and a schema to migrate later anyway if the shop ever hires. |
| A single shared login | Destroys the audit trail. The audit log records who changed what, and that is worth more than the convenience. |
| Rolling our own auth | Password storage, reset flows, session handling — weeks of work with real security consequences, replacing something Supabase gives for free and does better. |
| No auth at all (obscure URL) | The app holds the shop's complete inventory and supplier pricing. |

## Consequences

Anything an authenticated user can reach, both users can reach — including
destructive operations like [the bulk purge](0013-bulk-delete-is-a-purge.md).
There is no "Patti can't do that" layer, by design.

The storefront API is a separate concern and uses API-key auth rather than
these JWTs, because it is machine-to-machine.

## What would reverse this

The shop hiring anyone — an assistant, a bookkeeper, a seasonal helper. At
that point roles stop being hypothetical, and the migration is real work:
every endpoint gains a check and the UI gains conditional rendering. Worth
flagging to Patti as a cost of growth rather than discovering it the week
someone starts.
