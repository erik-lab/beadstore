# ADR-0011: Inventory as discrete units, not a running total

- **Date:** recorded 2026-12-29; decided at design approval
- **Status:** Accepted
- **Decided by:** Erik and Patti
- **Reconstructed** from `design/mvp-technical-design.md` §3–4 and the
  re-import behaviour in `design/inventory-intake.md`.

## Context

A product can be received more than once — the same bead bought twice, at
different prices, from different suppliers, into different drawers.

## Decision

Stock is held as `inventory_units`: discrete rows, each with its own cost,
vendor, location and received date. A product's availability is **derived**
from its units rather than stored as a number on the product.

## Rejected

| Option | Why not |
|---|---|
| A `quantity_on_hand` number on the product | Loses cost history. Two receipts at different prices blend into one figure, and the cost basis for a finished piece becomes a guess. |
| A number plus a separate cost history table | The same information, split across two places that can disagree. The units *are* the history. |
| Running total maintained by triggers | A denormalization to maintain and a source of drift, for a catalog of hundreds of products. |

## Consequences

Costing a finished piece can name the actual lot it drew from.

The visible consequence for Patti, and the one that surprises: **importing the
same source twice produces two units on one product, not a bigger number on
one unit.** That is correct — they are two lots — but it reads as duplication
until explained. This is documented in `design/inventory-intake.md` under
"Re-importing the same source" and covered by three tests.

Derived availability also means any query for "how many do I have" is a sum,
not a column read.

## What would reverse this

Scale. At tens of thousands of units the derived sum would want a materialized
total. Nowhere near that.
