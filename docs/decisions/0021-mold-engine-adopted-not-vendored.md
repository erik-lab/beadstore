# ADR-0021: Adopt the mold engine as app code rather than vendor or depend on it

- **Date:** recorded 2026-12-29; decided when the Mold Designer was built
- **Status:** Accepted
- **Decided by:** Erik
- **Reconstructed** from `design/mold-designer.md`.

## Context

The topographic mold engine already existed as a standalone repository
(`topo-mold`), still under active change there. Patti Back Office needed it.

## Decision

Bring it in as **ordinary app code** — not a pinned dependency, not a vendored
copy kept in sync. One copy, one history. The module header records the origin
commit (`b7ba4ae`) so the lineage stays traceable.

The original repository should be **archived rather than deleted**, keeping
the first-version history.

## Rejected

| Option | Why not |
|---|---|
| A vendored copy kept in sync with upstream | The worst case: it drifts, and **nothing detects the drift**. Two histories diverging silently. |
| A pinned package dependency | Means publishing and versioning a package for one consumer, and adds an install-time dependency to a build that is already the fragile step ([ADR-0009](0009-avoid-heavy-dependencies.md)). |
| A git submodule | All the sync cost of vendoring plus a checkout step that breaks on Windows at the worst moment. |
| Rewrite from scratch | The engine works and its assumptions are documented. |

## Consequences

Changes made here do not flow back to the original repository, and that is
accepted — the original is to be archived, so there is no "back" to flow to.

One change was made on arrival: the TIFF reader, swapping rasterio for
tifffile ([ADR-0009](0009-avoid-heavy-dependencies.md)).

The engine's 13 assumptions are documented in
`design/mold-engine-assumptions.md`, which is what makes adopted code
maintainable by someone who did not write it.

## What would reverse this

Another consumer of the engine. Two consumers is the point at which a real
package earns its publishing overhead.
