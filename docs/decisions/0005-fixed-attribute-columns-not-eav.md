# ADR-0005: Fixed attribute columns plus a JSON escape hatch

- **Date:** recorded 2026-12-29; decided at design approval
- **Status:** Accepted
- **Decided by:** Erik and Patti, as a non-blocking assumption at approval
- **Reconstructed** from `design/mvp-technical-design.md` §10.

## Context

Beads and findings have attributes — size, color, material, finish, shape,
hole size, plating, and a dozen more. These vary by category. A general
inventory system would model this with a generic attributes table.

## Decision

Fixed nullable columns on `products` for the known attributes, plus a nullable
`attributes_json` column as an escape hatch for anything ad hoc.

## Rejected

| Option | Why not |
|---|---|
| A generic attribute table (entity-attribute-value) | Every list query becomes a pivot. Filtering by two attributes becomes a self-join. For two categories with largely overlapping attributes, all cost and no benefit. |
| JSON only, no columns | Loses type checking and makes indexed filtering awkward. The product list filters on these. |
| Columns only, no JSON | No room for the attribute nobody anticipated, and there is always one. |

## Consequences

Queries are simple and the product list filters are straightforward. Adding a
genuinely new attribute means a migration, which is a small cost at this
cadence.

The attribute set is also what the AI intake parser extracts, so the columns
and the parse schema have to stay in step — and the parse schema has a hard
budget on them, which is where
[ADR-0012](0012-parse-schema-under-the-union-limit.md) comes in. Adding
attributes is therefore not quite free: it touches the model, a migration, the
parse schema, the review screen and the product form.

## What would reverse this

A third and fourth product category with attribute sets that barely overlap
the bead/finding ones — say, tools and packaging. At that point the columns
become mostly-null width and the generic table starts to earn itself. The
design doc flags this explicitly as the revisit condition.
