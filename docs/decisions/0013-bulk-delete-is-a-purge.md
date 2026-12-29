# ADR-0013: Bulk product delete is a real purge

- **Date:** 2026-12-29
- **Status:** Accepted — **scheduled for removal before go-live**
- **Decided by:** Erik ("In this case delete means delete/purge")

## Context

Patti was about to start experimenting with inventory imports, and needed a
way to clear out test products between runs. The app had no delete at all —
only archive ([ADR-0006](0006-archive-instead-of-delete.md)).

Archive is the wrong tool here, and not merely inadequate: **the intake
matcher only considers *active* products.** An archived test product does not
absorb a re-import of the same item; it quietly becomes a second product. So
archiving test data between runs actively corrupts the next test.

## Decision

A multi-select on the product list with a real delete. It removes the
product, its own inventory units, and its photos including the stored files.
Intake batch rows that referenced it have their links nulled rather than being
deleted, so import history survives.

A product held by business history — a sale, a finished piece, a catalog
listing, a purchase order line or a receipt line — is **kept, not deleted**,
with the reason naming what holds it. Reported per product, so one blocked
row does not strand the rest of the selection.

Capped at 200 ids per request, matching the list's page size, so one request
cannot wipe the catalog.

## Rejected

| Option | Why not |
|---|---|
| Archive, and teach the matcher to see archived products | Would make archiving resurrect retired products on import — a worse bug than the one being fixed, and it breaks archive's actual purpose. |
| A developer-only script | Patti needs this herself, between her own test runs, without asking Erik. |
| Cascade-delete everything including history | Silently destroys sales and piece records. The block-with-a-reason is the whole safety property. |
| Soft-delete with a purge job | More machinery than a temporary capability deserves. |

## Consequences

This is the **only** destructive operation in the app, and it is reachable by
any authenticated user, because there is no permission model
([ADR-0002](0002-supabase-auth-single-role.md)). It deletes from the same
database the deployed app uses, because dev and production are shared
([ADR-0004](0004-shared-database-no-production-separation.md)).

Those two facts are why this record exists. Individually each is an accepted
trade; together with a purge button they are a way to lose real inventory with
two clicks and a confirm dialog.

Verified in a real browser: select-all, indeterminate header state, and a
mixed delete where five products went and one on a purchase order was kept and
named.

## Removal trigger

**This capability is expected to be removed when the product goes live**, to
avoid misuse. Erik stated this at the time it was built.

It is temporary because its justification is temporary: it exists for the
period when Patti is repeatedly importing and clearing test data. Once the
inventory is real, every reason to have it has turned into a reason not to.

Removing it means: the `POST /products/delete` endpoint, `delete_products` in
`product_service.py`, the `ProductDeleteRequest`/`ProductDeleteResult`
schemas, the checkbox column and selection bar in `ProductsListPage.tsx`, and
the associated tests. The blocked-reason logic is worth keeping if a
single-product delete is ever wanted for a genuine mistake.

## What would reverse this

Go-live removes it. If a delete is wanted afterwards, it should come back
narrower: one product at a time, and only once there is a reason beyond
tidying tests.
