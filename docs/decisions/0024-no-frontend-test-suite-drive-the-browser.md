# ADR-0024: No frontend test suite; drive the real browser instead

- **Date:** recorded 2026-12-29
- **Status:** Accepted, with the gap stated
- **Decided by:** Erik, by not adding one; the browser-driving practice came later

## Context

The frontend has **no test runner at all** — `package.json` has `dev`,
`build`, `lint` and `preview`, and the dev dependencies are TypeScript,
oxlint and Vite. The README lists this under Known Limitations.

Meanwhile the backend has 400 tests. The asymmetry is deliberate: the backend
holds the business logic, and the frontend is largely forms and tables over
it.

## Decision

Verify the frontend by **driving the real browser** with Playwright against a
running backend and a seeded database — screenshot it, check the console for
errors, click the actual controls, assert on what the page says.

Not a committed suite. A scripted run performed when a change warrants it,
with the findings recorded in the commit message.

## Rejected

| Option | Why not |
|---|---|
| A component test suite (Vitest + Testing Library) | Tests the component's idea of the DOM, not the browser's. The defects actually found by browser runs — a tap target too small for a finger, a layout overflow, a control that renders but never fires — are invisible to it. |
| A committed Playwright E2E suite | The right answer with more than one developer. For one person it is a second codebase to maintain, and the fixtures drift from the backend faster than they catch anything. |
| Type-checking and linting alone | **Demonstrably insufficient.** On the Mold Designer, `tsc --noEmit` was clean and a browser run found three defects. On the bulk-delete work, the same: clean types, and the browser showed a 13×13px checkbox tap target on a phone. |
| Nothing | Every frontend change would reach Patti unverified. |

## Consequences

Regressions are not caught automatically. A change that breaks a page Erik
did not re-open stays broken until someone opens it. This is the real cost
and it is not small.

What the practice does catch is the class of defect that only exists at
render time: sizing, overflow, contrast, a control that is present but
unusable, an error that only appears in the console. The backend tests catch
the logic; the browser catches the presentation.

Each run must be reproducible from the repository — seed script, environment,
and the script that drives it — or it is a one-off that proves nothing later.

## What would reverse this

A second developer, or a frontend regression reaching Patti. Either makes a
committed E2E suite over the handful of critical paths worth its maintenance.
The Playwright scripts already written are the starting point.
