# ADR-0019: Build the Etsy integration against a local simulator

- **Date:** recorded 2026-12-29; decided in commit `7df83a2`
- **Status:** Accepted, with an acknowledged gap
- **Decided by:** Erik

## Context

The catalog should push to Etsy. There is no Etsy account yet, no Developer
Portal app, and no shop — and getting them is a separate piece of work with
its own approval delays.

## Decision

Build the full integration against a **local simulator** of Etsy's API, and
treat the integration as complete-but-unverified until a real shop exists.

Sync direction is one-way: our catalog is the source of truth, pushing to
Etsy.

## Rejected

| Option | Why not |
|---|---|
| Wait for a real Etsy account | Blocks the work on an external approval with no date. |
| Build against the live API with a test shop | Etsy has no sandbox. A "test" shop is a real shop with real listings, and mistakes are public. |
| Write it untested | The simulator at least exercises the request shapes, the OAuth flow, the token rotation and the error paths. |
| Two-way sync | Our catalog is authoritative. Pulling Etsy edits back in means conflict resolution for a shop with one operator. |

## Consequences

**The integration has never run against Etsy.** That is a real gap and is
tracked in [`../owner/open-questions.md`](../owner/open-questions.md). The
simulator accepts what the code sends, which means the code is self-consistent
and not necessarily correct.

One concrete instance of the gap, caught later: the push form took
`taxonomy_id`, `shipping_profile_id` and `return_policy_id` as free-text
numbers defaulting to `"1"` — *which only ever worked because the simulator
accepted anything*. They are Etsy's own IDs, meaningful only inside a live
shop. Fixing it (`80f6365`) meant fetching them from the connected shop, and
confirming the API paths **against published sources rather than guessing** —
shipping profiles live at `/shipping-profiles`, not where the code assumed.

`updateListing`'s `state` parameter remains unverified for the same reason.

## What would reverse this

A real Developer Portal app and shop. At that point the simulator stays as a
test fixture, but every assumption it validated needs rechecking against the
live API — the taxonomy-ID bug is the template for what to expect.
