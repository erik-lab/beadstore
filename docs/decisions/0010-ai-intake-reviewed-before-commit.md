# ADR-0010: AI intake is always reviewed before commit

- **Date:** recorded 2026-12-29; decided when Import Inventory was built
- **Status:** Accepted
- **Decided by:** Erik
- **Reconstructed** from `design/inventory-intake.md`.

## Context

Import Inventory takes a photo, spreadsheet, PDF or typed sentence and uses a
model to extract products and stock. The model is not reliable enough to write
straight into the inventory, and never will be for a source like a
handwritten stock count.

## Decision

Parse into a **staging batch** of rows that nothing downstream can see. A
review screen shows every row, flags every gap, indicates per field whether a
name is new or already on file, and lists exactly what would be created
(`will_create`) before anything is committed. Only an explicit commit writes
to the inventory.

Each row commits in its own savepoint, so one bad row cannot discard the rest.
Error text is written *outside* the savepoints, because a rollback would
otherwise undo the explanation the reviewer needs.

## Rejected

| Option | Why not |
|---|---|
| Commit directly, let Patti fix mistakes afterwards | Fixing an inventory you cannot trust is worse than typing it. And a wrong product created by a parse is hard to spot later — it looks like a product. |
| Confidence threshold: auto-commit high-confidence rows | The model's confidence is not calibrated against this domain, and a silent auto-commit is exactly the thing that erodes trust in the whole feature. |
| One transaction for the whole batch | One unparseable row discards twenty good ones. |

## Consequences

Importing is two steps, not one. That is the point: Patti sees what the
machine understood before it becomes real.

Gap flagging makes a null *useful* — an unstated field becomes a visible
prompt rather than a silent blank. That design choice is what makes
[ADR-0012](0012-parse-schema-under-the-union-limit.md) a genuine constraint
rather than a technicality, because nullability is load-bearing here.

## What would reverse this

Nothing. Even if parse quality became excellent, the review step is what makes
the feature trustworthy, and the cost is one screen.
