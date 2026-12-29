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
