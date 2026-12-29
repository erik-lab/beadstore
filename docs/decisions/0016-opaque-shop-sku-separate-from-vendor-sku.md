# ADR-0016: The shop's product code is opaque, server-generated, and separate from the supplier's

- **Date:** recorded 2026-12-29; decided in commit `787eedd`
- **Status:** Accepted
- **Decided by:** Erik

## Context

`products.sku` was doing two jobs. It was UNIQUE and meant to identify a
product, but the inventory importer filled it with whatever code the supplier
happened to list on a spreadsheet or invoice. Those are different things, and
the collision was already costing rows their code — the importer had a
workaround that dropped a SKU rather than failing the row.

## Decision

Split them.

- **`sku`** is the shop's own code. Generated server-side at create, never
  client-settable, never reassigned. Absent from `ProductCreate` and
  `ProductUpdate` entirely rather than merely ignored.
- **`vendor_sku`** is the supplier's, deliberately **not** unique. The
  importer writes here.

Format: `BS-` plus 5 Crockford base32 characters plus a check character, e.g.
`BS-7K3QZ4`.

## Rejected

| Option | Why not |
|---|---|
| One SKU field for both | The cause of the original bug. Two different identifiers with different uniqueness rules cannot share a column. |
| A descriptive code like `BEAD-GLASS-001` | Looks helpful until something is recategorized, and then it **lies permanently**. Classification belongs in the database where it can change. |
| A sequential counter | Needs locking, needs migrating, and leaks the catalog's size to anyone who sees a label. |
| Plain base32 or hex | Crockford's alphabet drops I, L, O and U, so a code survives being read aloud and typed back — which is what happens with a bin label. |
| Let the client set the SKU | It ends up on a bin label and on Etsy before anyone would think to edit it. Immutability is the point. |
| Unique `vendor_sku` | Vendors reuse each other's codes, and the same item arrives under different ones. Uniqueness here is simply false. |

## Consequences

The importer's SKU-collision workaround is gone along with its cause.

A product's code is stable for the life of the product, which is what makes it
safe to print. The cost is that it carries no information — you cannot tell
what `BS-7K3QZ4` is without looking it up. That is deliberate.

## What would reverse this

Nothing. The failure mode of descriptive codes is well understood and the
random-draw approach has no scaling limit at this catalog size.
