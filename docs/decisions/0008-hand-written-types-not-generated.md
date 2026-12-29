# ADR-0008: Hand-written frontend types instead of generated

- **Date:** recorded 2026-12-29
- **Status:** Accepted by default, not endorsed
- **Decided by:** nobody explicitly — this is a recommendation that was never
  acted on, recorded here because the absence is itself load-bearing.

## Context

The design document recommended generating frontend TypeScript types from the
FastAPI OpenAPI schema (`openapi-typescript`), to keep frontend and backend in
sync without a hand-maintained parallel type system. §10 lists it under
Recommendations; the README lists the current state under Known Limitations.

It was never done. `frontend/src/lib/types.ts` mirrors the Pydantic schemas by
hand.

## Decision

Record the status quo honestly rather than let a recommendation sit unexamined
in a design doc: types are hand-written, and that is the working arrangement
until someone changes it.

## Rejected

Nothing was weighed — this is drift, not a choice. But the reasons it has not
hurt enough to fix are real:

| Consideration | Current reality |
|---|---|
| Drift between backend and frontend types | Caught in practice by `npx tsc --noEmit` plus the fact that one person writes both sides in the same sitting. |
| Cost of the generator | A build step, a committed generated file, and a toolchain that has to run on a Windows development setup that is already the fragile part. |

## Consequences

Every schema change needs a matching edit in `types.ts`, remembered by hand. A
field added to a Pydantic model and forgotten on the frontend fails at runtime
as `undefined`, not at compile time.

This has not caused a production bug so far, which is the only reason it is
still acceptable.

## What would reverse this

A second developer, or the first drift bug that reaches Patti. Either makes
the generator worth the build step.
