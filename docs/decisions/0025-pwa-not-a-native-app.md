# ADR-0025: A PWA, not a native app

- **Date:** recorded 2026-12-29
- **Status:** Accepted
- **Decided by:** Erik
- **Reconstructed** from `design/pwa-install-instructions.md` and the
  service-worker build step.

## Context

Patti uses the tool on a laptop and potentially on a phone while standing at
a drawer of beads. A browser tab is a poor fit for something used that way.

## Decision

A Progressive Web App. The same website, installable to a laptop dock or a
phone home screen, with its own window and icon. The build stamps a service
worker version (`scripts/stamp-sw-version.mjs`).

**Explicitly online-only.** Nothing is available offline in this version, and
the install instructions say so plainly rather than implying otherwise.

## Rejected

| Option | Why not |
|---|---|
| A native iOS/Android app | A second codebase, two app stores, review cycles, and a build toolchain — for two users. Nothing in the app needs a native capability. |
| React Native or similar | One codebase in theory, in practice a third platform's worth of problems, and still an app-store relationship. |
| Browser tab only | Works, but lives among thirty other tabs and has no icon. The install is most of the perceived difference between "a website" and "my tool". |
| Offline support with sync | The genuinely hard version of this. Inventory edited offline on two devices needs conflict resolution, and the app is used in one shop by one person with wifi. |

## Consequences

Installation is a browser affordance, which means it differs per browser and
has to be *explained* — hence a whole document of install instructions with
per-platform steps. That is friction a native app would not have.

Online-only means the app is useless in a dead spot. Accepted, and stated up
front so it is not discovered as a bug.

The service worker needs its version stamped at build time, or a deployed
change can be masked by a cached shell — a failure mode that looks like "the
fix didn't deploy".

## What would reverse this

A real need to work without a connection — inventory counts in a storage unit
with no signal, say. That is a substantial piece of work and should be
costed as such rather than treated as a PWA setting.
