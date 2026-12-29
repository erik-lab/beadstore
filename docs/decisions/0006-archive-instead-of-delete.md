# ADR-0006: Archive instead of delete, for everything

- **Date:** recorded 2026-12-29; decided at design approval
- **Status:** Accepted (one deliberate exception: ADR-0013)
- **Decided by:** Erik and Patti, as a non-blocking assumption at approval
- **Reconstructed** from `design/mvp-technical-design.md` §10.

## Context

Vendors, locations, products, catalog listings, purchase orders, receipts,
receipt lines and inventory units can all become obsolete. Something has to
happen when Patti is done with one.

## Decision

Status flags and `voided_at` timestamps. Nothing is hard-deleted. Archived
records stay in the database, drop out of the default lists, and keep their
history intact.

## Rejected

| Option | Why not |
|---|---|
| Hard deletes | Breaks referential history. A deleted vendor orphans its purchase orders; a deleted product makes last year's sales unreadable. |
| Cascade deletes | Same, but worse, and silently. |
| Delete only when unreferenced | The check is the useful part — but at MVP there was no UI to explain a refusal, so it would have read as an unexplained failure. (This is roughly what [ADR-0013](0013-bulk-delete-is-a-purge.md) later built, with the explanation.) |

## Consequences

History is never lost, which matters for a business whose records are its
accounting.

The cost surfaced later, and is worth knowing: **the intake matcher only
considers *active* products.** So an archived product does not absorb a
re-import of the same item — it quietly becomes a second product. Archiving
is the right tool for retiring something with history; it is the wrong tool
for clearing out test data, which is exactly why ADR-0013 exists.

## What would reverse this

Nothing foreseeable for business records. The exception carved out in
ADR-0013 is for test data, and is scheduled to be removed.
