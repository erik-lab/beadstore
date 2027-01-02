# The system as built

**Current state, December 2026.** What exists, where it lives, and how well
each part is verified.

This document exists because
[`mvp-technical-design.md`](mvp-technical-design.md) is a **historical
approval document**, frozen at the design that was signed off before the
build. It lists 14 route groups; the app has about 40 routes and 24 routers.
It calls product images "placeholders only" and lists AI extraction and
automated vendor import as deferred — all three are built. Read it for the
reasoning behind the core data model, not as a description of what runs.

When this document and the code disagree, the code is right and this is a bug.

---

## Shape

| | |
|---|---|
| Backend | FastAPI, 24 routers, 18 services, 26 models, 16 migrations |
| Frontend | React + Vite + TypeScript, ~40 routes |
| Tests | 400 backend; **none** on the frontend ([ADR-0024](../decisions/0024-no-frontend-test-suite-drive-the-browser.md)) |
| Database | Supabase Postgres, shared between local and deployed ([ADR-0004](../decisions/0004-shared-database-no-production-separation.md)) |
| Deployment | One Render Web Service, API and frontend same-origin ([ADR-0003](../decisions/0003-one-render-service-same-origin.md)) |

---

## Feature areas

Status means: **Live** — built, tested, and exercised by a person.
**Built** — complete and tested, but never used in anger.
**Simulated** — works against a stand-in, never against the real external
system. **Scaffolding** — exists, nothing uses it yet.

### Core inventory — the original MVP

| Area | Status | Code | Tests |
|---|---|---|---|
| Products | Live | `routers/products.py`, `services/product_service.py` | 17 |
| Product categories & subtypes | Live | `routers/product_categories.py` | — |
| Inventory units | Live | `routers/inventory_units.py` | 5 |
| Catalog listings | Live | `services/catalog_service.py` | 4 + 4 derived-availability |
| Vendors, Locations | Live | `routers/vendors.py`, `locations.py` | — |
| Supplier orders | Live | `routers/purchase_orders.py` | 4 |
| Receiving & discrepancies | Live | `services/receiving_service.py` | 8 + 3 retroactive |
| Dashboard & operations views | Live | `routers/dashboard.py` | — |
| Shop SKU generation | Live | `services/sku_service.py` | 18 — [ADR-0016](../decisions/0016-opaque-shop-sku-separate-from-vendor-sku.md) |

> **Note the test distribution.** This is the part Patti uses most and the
> part with the least coverage — purchase orders have 4 tests, inventory
> units 5, catalog listings 4. The newer features have ten to twenty times
> as many. That inversion is worth knowing before trusting a change here.

### Added after the MVP, at Patti's request

| Area | Status | Code | Design doc | Tests |
|---|---|---|---|---|
| **Import Inventory** (AI intake) | Live | `services/intake_{parse,extract,service}.py` | [inventory-intake.md](inventory-intake.md) | 84 |
| **Order Email Scan** | Built | `services/{gmail,outlook}_service.py`, `email_match.py` | — | 24 + 2 |
| **Product photos** | Live | `services/image_service.py`, `core/storage.py` | [product-images.md](product-images.md) | 87 |
| **Piece Creations** | Built | `services/piece_service.py` | — | 13 — [ADR-0020](../decisions/0020-pieces-extend-products-not-a-parallel-system.md) |
| **Mold Designer** | Built | `services/mold_service.py` | [mold-designer.md](mold-designer.md), [assumptions](mold-engine-assumptions.md), [overview](mold-engine-overview.md) | 35 |
| **Audit log** | Live | `models/audit_log.py`, `before_flush` listener | — | 4 — [ADR-0018](../decisions/0018-scaffolding-ahead-of-need.md) |
| **Settings** (avatar, theme) | Live | `routers/auth.py` | — | — |
| Sign-in allowlist | Live | `core/security.py` | [ADR-0026](../decisions/0026-a-valid-login-is-not-an-authorization.md) | 7 |
| Two-step sign-in (TOTP) | Built, not enforced | `core/security.py`, `lib/mfa.ts`, `pages/settings/TwoFactorSection.tsx` | [ADR-0027](../decisions/0027-a-password-is-one-lock-not-two.md) | 6 |
| MFA break-glass (manual) | Built, never run for real | `scripts/clear_mfa_factor.py` | [ADR-0028](../decisions/0028-break-glass-for-a-lost-authenticator.md) | stub-tested |
| **Hints** | Live | `routers/hints.py` | — | 5 |

Two of these were on the MVP's *deferred* list and were built anyway when
Patti asked: AI extraction/OCR, and automated vendor import.

### Outward-facing tiers

| Area | Status | Code | Design doc | Tests |
|---|---|---|---|---|
| Storefront API | **Built, unused** | `services/storefront_service.py` | [api-tiers-work-plan.md](api-tiers-work-plan.md) | 9 — [ADR-0017](../decisions/0017-storefront-api-is-a-separate-face.md) |
| Etsy integration | **Simulated** | `services/etsy_{service,sync_service}.py` | api-tiers-work-plan.md | 30 — [ADR-0019](../decisions/0019-etsy-against-a-local-simulator.md) |
| API-key auth / clients | Built | `core/api_keys.py`, `routers/api_clients.py` | api-tiers-work-plan.md | 8 |
| Sales | Built | `services/sales_service.py` | — | 8 |
| `shops` table | **Scaffolding** | `models/shop.py` | — | — |

> **Etsy has never run against Etsy.** Everything in that column was
> verified against a local simulator. See ADR-0019 for why, and for the one
> bug that proves the gap is real.

---

## Data model, grouped

26 models. The relationships that matter:

**Catalog and stock**
`Product` ← `InventoryUnit` (many; each its own lot, cost, vendor, location,
date — [ADR-0011](../decisions/0011-inventory-as-units-not-a-running-total.md))
· `ProductCategory` · `AttributeOption` · `ProductImage` · `CatalogListing`
(what's offered, distinct from what's owned)

**Buying and receiving**
`Vendor` → `PurchaseOrder` → `PurchaseOrderLine` → `Receipt` → `ReceiptLine`
→ `InventoryUnit` · `Location` · `InventoryAdjustment` (every stock mutation)

**Making**
`PieceCreation` consumes `InventoryUnit` lots and produces a `Product` with
`source_type = assembled`

**Importing**
`InventoryIntake` batch → rows, staged and reviewed before anything commits
([ADR-0010](../decisions/0010-ai-intake-reviewed-before-commit.md))
· `EmailAccount` (encrypted refresh tokens — [ADR-0014](../decisions/0014-server-mediated-oauth-for-mailboxes.md))

**Selling outward**
`Sale` → `SaleLine` · `EtsyAccount` · `EtsyListingSync` · `EtsyListingImage`
· `ApiClient`

**Cross-cutting**
`AuditLog` (automatic, every `AuditMixin` model) · `Profile` · `Hint`
· `MoldJob` · `Shop` (scaffolding)

Conventions: `UUIDPKMixin` / `TimestampMixin` / `AuditMixin`; JSON stored as
`Text` with property accessors; `sa.Uuid()` with Python-side defaults;
`Enum(..., native_enum=False)`. These keep the schema inside the
SQLite/Postgres intersection — [ADR-0022](../decisions/0022-sqlite-for-tests-postgres-in-production.md).

---

## What is not here

No customers, customer orders, payments, tax, shipping, barcodes, roles or
permissions, multi-currency, or offline support. Some were deferred at design
time; some were never wanted. See
[`../owner/glossary.md`](../owner/glossary.md) for the list as Patti would
need it explained.

## Weakest points, honestly

1. **Core CRUD is the least tested part of the system** (see the note above),
   and it is the part in daily use.
2. **Etsy is unverified against Etsy**, and the storefront API has no
   consumer.
3. **No frontend tests at all.** Browser runs substitute, when someone
   remembers.
4. **Local development and the deployed app share one database.** Fine while
   the data is disposable; that is about to stop being true.
5. **The approved design document no longer describes the system**, which is
   what this document exists to compensate for — and which means §3's data
   model and §6a's terminology table are now the only parts of it that
   should be trusted as current.
