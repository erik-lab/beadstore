# Decision records

One file per decision, numbered in the order they were recorded. The number is
an identifier, not a ranking.

## Why these exist separately from the design docs

A design doc says what the system does. It rarely says what was *considered and
rejected*, under what constraint, and what would have to change for the answer
to flip. That missing piece is what an owner needs when asking "why can't we
just…", and it is the single most common owner question.

Most of this material previously lived only in commit messages and in
conversation transcripts that are not durable. These records exist so a later
reader — a person or an agent — does not re-propose an option that was already
examined and rejected for a reason that still holds.

## Format

Short. Each record answers five things:

- **Context** — what was true that forced a choice.
- **Decision** — what was chosen.
- **Rejected** — the real alternatives and why each lost. This is the valuable
  part; a record without it is barely worth writing.
- **Consequences** — what this makes easy, and what it makes awkward.
- **What would reverse this** — the conditions under which the answer changes.

Use [`TEMPLATE.md`](TEMPLATE.md).

## Rules

**Append-only.** A record is a statement about a moment. Superseding one means
writing a new record and adding a `Superseded by` line to the old — never
editing the old one to agree with the present. The history of changed minds is
the point.

**Backfilled records are marked as such.** Records reconstructed from commit
messages and design docs after the fact carry a `Reconstructed` note with the
sources. They are reliable about the decision and less reliable about exactly
what was weighed at the time.

**Only real decisions.** If there was no plausible alternative, there is no
decision to record.

## Index

| # | Decision | Status |
|---|---|---|
| [0001](0001-one-documentation-corpus.md) | One documentation corpus, not split by audience | Accepted |
| [0002](0002-supabase-auth-single-role.md) | Supabase Auth with a single role, no permission model | Accepted |
| [0003](0003-one-render-service-same-origin.md) | One Render service serving API and frontend same-origin | Accepted |
| [0004](0004-shared-database-no-production-separation.md) | Local and deployed share one database | Accepted, with known risk |
| [0005](0005-fixed-attribute-columns-not-eav.md) | Fixed attribute columns plus a JSON escape hatch | Accepted |
| [0006](0006-archive-instead-of-delete.md) | Archive instead of delete, for everything | Accepted |
| [0007](0007-supabase-storage-for-photos.md) | Supabase Storage for product photos | Accepted |
| [0008](0008-hand-written-types-not-generated.md) | Hand-written frontend types instead of generated | Accepted by default, not endorsed |
| [0009](0009-avoid-heavy-dependencies.md) | Avoid heavy dependencies; write the format instead | Accepted |
| [0010](0010-ai-intake-reviewed-before-commit.md) | AI intake always reviewed before commit | Accepted |
| [0011](0011-inventory-as-units-not-a-running-total.md) | Inventory as discrete units, not a running total | Accepted |
| [0012](0012-parse-schema-under-the-union-limit.md) | Hold the parse schema under the union limit, don't chase a model | Accepted |
| [0013](0013-bulk-delete-is-a-purge.md) | Bulk product delete is a real purge | Accepted, **scheduled for removal** |
| [0014](0014-server-mediated-oauth-for-mailboxes.md) | Mailbox OAuth moved server-side so tokens can persist | Accepted |
| [0015](0015-errors-name-the-real-cause.md) | An error message names the real cause | Accepted — standing principle |
| [0016](0016-opaque-shop-sku-separate-from-vendor-sku.md) | Opaque server-generated SKU, separate from the vendor's | Accepted |
| [0017](0017-storefront-api-is-a-separate-face.md) | The storefront API is a separate face, not a filtered view | Accepted |
| [0018](0018-scaffolding-ahead-of-need.md) | Build scaffolding ahead of need when retrofitting would be worse | Accepted — standing principle |
| [0019](0019-etsy-against-a-local-simulator.md) | Build the Etsy integration against a local simulator | Accepted, with an acknowledged gap |
| [0020](0020-pieces-extend-products-not-a-parallel-system.md) | A finished piece is a Product, not a parallel system | Accepted |
| [0021](0021-mold-engine-adopted-not-vendored.md) | Adopt the mold engine as app code, not vendor or depend | Accepted |
| [0022](0022-sqlite-for-tests-postgres-in-production.md) | SQLite in memory for tests, Postgres everywhere real | Accepted, with a known blind spot |
| [0023](0023-unknown-vendor-is-a-real-row.md) | "Unknown Vendor" is a real row, not a null | Accepted |
| [0024](0024-no-frontend-test-suite-drive-the-browser.md) | No frontend test suite; drive the real browser | Accepted, with the gap stated |
| [0025](0025-pwa-not-a-native-app.md) | A PWA, not a native app | Accepted |
| [0026](0026-a-valid-login-is-not-an-authorization.md) | A valid Supabase login is not an authorization | Accepted |
| [0027](0027-a-password-is-one-lock-not-two.md) | A password is one lock, not two — TOTP behind a rollout flag | Accepted |
| [0028](0028-break-glass-for-a-lost-authenticator.md) | Break glass for a lost authenticator | Accepted |

## Standing principles

Three of these are not one-off choices but rules applied repeatedly. They are
the ones most worth reading before proposing a change:

- [0015](0015-errors-name-the-real-cause.md) — an error message names the real
  cause, distinguishes transient from permanent, and never blames a component
  it has not checked.
- [0018](0018-scaffolding-ahead-of-need.md) — build ahead of need only when
  retrofitting gets *harder*, not merely later.
- [0009](0009-avoid-heavy-dependencies.md) — write the format when the needed
  subset is small and well-specified; keep heavy libraries lazy and optional.
