# ADR-0023: "Unknown Vendor" is a real row, not a null

- **Date:** recorded 2026-12-29; decided at design approval
- **Status:** Accepted
- **Decided by:** Erik and Patti, as a non-blocking assumption at approval
- **Reconstructed** from `design/mvp-technical-design.md` §10 and
  `receiving_service.py`.

## Context

Stock sometimes arrives without a known supplier — an old drawer, a gift, a
receipt that cannot be found. Receiving has to handle it.

## Decision

A real seeded `vendors` row named `Unknown Vendor`
(`receiving_service.UNKNOWN_VENDOR_NAME`), rather than a nullable vendor
foreign key.

## Rejected

| Option | Why not |
|---|---|
| Nullable `vendor_id` | Pushes a null check into every join, every report and every screen that shows a supplier. Nullable foreign keys spread edge cases through code that otherwise has none. |
| Refuse to record stock without a vendor | The stock exists whether or not its paperwork does. Refusing it means the inventory is wrong, which is worse. |
| A sentinel UUID constant | Same as a real row, but invisible in the vendors list and impossible for Patti to see or rename. |

## Consequences

Every query that joins to a vendor gets a row, so reporting and grouping work
without special cases.

The cost is that `Unknown Vendor` appears in the vendor list as though it were
a supplier, and can in principle be archived or renamed — which would be a
mess. It is matched by name rather than by a pinned ID.

It also means "how much did I buy from each supplier" has a bucket that is not
a supplier, which is arguably the honest answer.

## What would reverse this

Nothing. The nullable-FK alternative is well understood to be worse at this
scale.
