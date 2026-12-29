# ADR-0020: A finished piece is a Product, not a parallel inventory system

- **Date:** recorded 2026-12-29; decided in commit `bd9132d`
- **Status:** Accepted
- **Decided by:** Erik

## Context

Patti makes jewelry from the beads she stocks. A finished necklace is
something she holds, costs, and sells — like a product — but it arrives by
being *made* rather than bought, and making it consumes other products.

## Decision

A piece **is** a Product, distinguished by `source_type`
(`purchased` | `assembled`). It enters inventory via a `PieceCreation` build
event instead of a purchase order. This expands the existing
Product / InventoryUnit / CatalogListing trio rather than adding a second one.

Components optionally link to a **specific InventoryUnit lot** each, validated
against on-hand stock and decremented through the existing
`InventoryAdjustment` trail (new `consumed_in_piece` type) rather than a new
untracked mutation path.

`creation_cost` auto-estimates as the sum of linked components' costs, is
always manually overridable, and is left blank — fillable later — when neither
is available.

Cancelling a piece creation reverses it: offsetting adjustments restore the
consumed quantities, and the piece is archived.

## Rejected

| Option | Why not |
|---|---|
| A separate `pieces` table with its own inventory and listings | Everything downstream — catalog listings, sales, stock, the product list — would need to handle two kinds of thing everywhere. Two parallel systems to keep in step forever. |
| A new stock-mutation path for component consumption | Bypasses `InventoryAdjustment`, so consuming beads into a piece would be invisible to the audit trail that covers every other stock change. |
| Decrement from the product total, not a specific lot | Loses which lot was consumed, and with it the piece's real cost basis — the whole reason inventory is tracked as units ([ADR-0011](0011-inventory-as-units-not-a-running-total.md)). |
| Require a creation cost | Patti will not always know it at the moment of recording, and forcing a number produces a wrong one. Blank and fillable is honest. |

## Consequences

Every feature that works on products works on pieces for free — listing,
selling, costing, photos, archiving.

The cost is that `source_type` has to be respected anywhere the distinction
matters, and a reader of the `products` table sees two conceptually different
things in one place.

Reversibility was built in from the start, which is unusual here and right:
a piece creation is the one operation that destroys stock as a side effect.

## What would reverse this

Pieces acquiring enough of their own structure — multi-stage builds, work in
progress, labour tracking — that `source_type` stops carrying the difference.
