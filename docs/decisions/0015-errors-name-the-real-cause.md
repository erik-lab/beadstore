# ADR-0015: An error message names the real cause, not the symptom

- **Date:** recorded 2026-12-29; established by repetition rather than a single decision
- **Status:** Accepted — a standing principle
- **Decided by:** emerged across a dozen commits; recorded here because it is a
  design rule, not an accident.

## Context

This project has one user who is not its developer, and the developer is not
on call. When something fails, the only diagnostic channel is **what the
message says**. A message that reports the symptom rather than the cause turns
a two-minute fix into an exchange of screenshots.

At least a dozen commits exist solely to fix this, which is what makes it a
principle rather than a habit:

- `ce04102` — don't blame the bucket when the real problem is a missing package
- `5a0b1ce` — match `check_storage`'s advice to the actual failure
- `c6a5830` — report *why* the OS trust store didn't take effect, not just that it didn't
- `193f4c1` — surface the service's own error code instead of a bare HTTP status
- `e9b59f1` — surface Microsoft's actual token-exchange error instead of a generic one
- `a35d27d` — OAuth callback crashing with a raw 500 instead of a friendly error
- `975ff4a` — don't auto-close the OAuth popup on failure, so the error can be read
- `0578c47` — `check_product_images`: stop blaming the wrong machine
- `1b2495f` — report the secret's length rather than asserting a required one

## Decision

Three rules, applied wherever a failure can reach a human:

1. **Report the upstream system's own explanation**, not your summary of it.
   A bare status code is never enough. The intake parser logs Anthropic's
   actual message, which is the only reason the second and third parse bugs
   were findable at all
   ([ADR-0012](0012-parse-schema-under-the-union-limit.md)).

2. **Distinguish "retrying will help" from "retrying won't."** A 400 from an
   API means this code sent something invalid; it is never transient, and
   telling Patti to try again wastes her time. The intake endpoint says
   "misconfigured on the server, so retrying won't help" for exactly this.

3. **Don't blame a component you haven't checked.** A storage failure caused
   by a missing Python package should not say the bucket is unreachable. The
   wrong diagnosis is worse than none, because it sends the fix in the wrong
   direction — `0578c47` exists because a check blamed the wrong machine.

## Rejected

| Option | Why not |
|---|---|
| Generic user-facing messages, details in logs only | Patti cannot read the logs, and Erik is not watching them. The message is the diagnostic channel. |
| Surface raw stack traces | Unreadable, and leaks internals to a surface that is at least theoretically reachable. |
| Fix each case as it comes up, without a rule | That *was* the approach, and it produced the nine commits above. |

## Consequences

Error paths carry more code than they otherwise would, and some of it is
checking a thing in order to describe it accurately.

A silent failure is treated as a **bug of the same severity as a wrong
result**. The clearest case: local storage on Render accepted uploads and
served photos back correctly, then lost them all on the next deploy. It went
unnoticed for days, and the fix was a guard that turns it into a loud startup
error ([ADR-0007](0007-supabase-storage-for-photos.md)).

## What would reverse this

Nothing. If anything the rule tightens as the number of people who can
interpret a failure stays at one.
