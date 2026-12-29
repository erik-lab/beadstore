# Glossary

Shared vocabulary between Patti, Erik, and anything reading this corpus. The
entries that matter most are the ones where an everyday bead-shop word and a
system word diverge, or where one word means two things.

The canonical UI wording table is `design/mvp-technical-design.md` §6a. This
document is the conceptual companion: what the words *mean*, not only how they
are rendered.

---

## The distinctions that cause confusion

### Product vs. Inventory Unit

A **product** is the *kind of thing*: "8mm Round Czech Glass, black". One row,
one name, one set of attributes.

An **inventory unit** is a *specific quantity you received*: 12 strands,
bought from Fire Mountain on 3 March at $3.50, sitting in drawer 4.

One product has many inventory units. This is the single most important
distinction in the system and the one that surprises people — see
[ADR-0011](../decisions/0011-inventory-as-units-not-a-running-total.md).

> **Consequence:** importing the same file twice gives you **one product with
> two units**, not a product with a bigger number. Both receipts are kept
> separately because they have different costs, dates and suppliers.

### Strand — three meanings

Watch this one; it is genuinely ambiguous in the shop's own speech.

1. **A unit type.** "5 strands of rondelles" — the thing you bought 5 of.
   This is `unit_type = strand`.
2. **A physical property of a product.** "Beading Wire 49 strand" — the wire's
   construction. This lives in the product *name*, not the unit type.
3. **Loosely, a product.** "I'm out of that strand."

Only (1) is a system concept.

### Piece vs. Product

A **product** is inventory — something bought, held, and used.

A **piece** (a *finished piece*, `piece_creations`) is something Patti *made*,
consuming products. A necklace is a piece; the beads on it are products.

### Lot

An internal costing concept. `unit_type = lot` exists in the database but is
**deliberately never offered in a dropdown** — it is used only where costing
rollups need it. If "lot" appears on a screen, that is a bug.

Informally, "lot" is also used in conversation to mean "one inventory unit" —
one batch received at one price. That informal sense is accurate and useful;
it just is not the dropdown value.

### Archive vs. Delete

**Archive** keeps the record and hides it. The default for everything —
[ADR-0006](../decisions/0006-archive-instead-of-delete.md).

**Delete** removes it permanently. Exists only as the bulk product purge, is
the single destructive operation in the app, and is
[scheduled for removal before go-live](../decisions/0013-bulk-delete-is-a-purge.md).

> **Trap worth knowing:** the import matcher only looks at **active**
> products. An archived product will not absorb a re-import of the same item —
> it silently becomes a second product. Archive is for retiring things with
> history; it is not for clearing test data.

### Catalog Listing vs. Product

A **product** is what Patti owns. A **catalog listing** is what she offers for
sale — possibly a different name, price and description, possibly bundling or
dividing products. Separating them means the sale price and the shop's
internal record can differ without either lying.

---

## Words the UI deliberately translates

| What Patti sees | What the system calls it |
|---|---|
| Supplier order | `purchase_orders` |
| Ordered | `purchase_orders.status = submitted` |
| Received item | `receipt_lines` |
| Discrepancy (Shortage, Overage, Substitution, Damaged, Unresolved) | `receiving_status` |
| Inventory unit / stock record | `inventory_units` |

Internal enum values should never reach a Patti-facing screen. §6a of the
technical design is the source of truth for that mapping.

---

## Features by their in-app names

| Name | What it does |
|---|---|
| **Import Inventory** | AI intake: photo, spreadsheet, PDF or typed sentence → reviewed rows → stock. `design/inventory-intake.md` |
| **Order Email Scan** (*Record Order*) | Reads supplier order confirmations from a connected Gmail or Outlook account. |
| **Quick Receive** | Fast path for logging a delivery against an order. |
| **Piece Creations** | Recording a finished piece and the products it consumed. |
| **Mold Designer** | Turns a place on a map into a 3D-printable topographic piece or casting mold. `design/mold-designer.md` |
| **Utilities** | Locations and other occasional admin. |

---

## Things that are *not* in the system

Worth knowing so nobody promises them:

- **Customers.** No customer records, no customer orders. Sales are recorded,
  buyers are not.
- **Payments or tax.** Entirely out of scope.
- **Shipping.** Not modelled.
- **Barcodes.** Deferred at design time, never built.
- **Roles or permissions.** Both users can do everything
  ([ADR-0002](../decisions/0002-supabase-auth-single-role.md)).
- **Multi-currency.** USD only.
