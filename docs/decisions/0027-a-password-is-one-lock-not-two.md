# 0027. A password is one lock, not two

**Date:** 2027-01-01
**Status:** Accepted
**Follows:** [0026 — A valid login is not an authorization](0026-a-valid-login-is-not-an-authorization.md)

## Context

ADR-0026 closed the door on *who* may sign in: an address has to be on the
allowlist before a first-time login provisions a profile. That fixes the
wrong question being asked, but it does nothing about the right one being
answered with a stolen password. An allowlisted address whose password leaks
— reused on another site, phished, or guessed by something working through a
credential dump — walks straight in, and the allowlist waves it through,
because the address is exactly the one it was told to expect.

Erik raised this directly: "we need to revisit the login capabilities given
the rash of AI driven hacking and credential attacks going on. Our exposure
is small now, but it is better to be prepared than surprised."

The exposure is not nothing. Behind this login are supplier invoices, cost
prices, a connected email mailbox, and the ability to delete products
outright (0013). The shop is two people. Neither is going to notice an
unfamiliar session in an audit log.

Supabase already has TOTP enabled on the project, so the second factor costs
no new service and no new dependency.

## Decision

Enforce a second factor from the `aal` claim in the Supabase JWT, behind a
`REQUIRE_MFA` setting that ships **off**.

Three things make this safe to turn on later without locking the shop out of
its own app:

1. **`get_current_user` is the enforcing dependency.** The 22 routers that
   already depend on it gain the check without being edited. Opting *out*
   takes a deliberate act — the non-enforcing `get_current_user_any_factor`
   — rather than opting in being something a new router can forget.
2. **`/auth/me` is the one deliberate exemption.** It is how the frontend
   discovers a factor is needed. Gate it and someone who has not yet
   enrolled can never load the app far enough to enrol.
3. **Enrolment talks to Supabase directly, not through our API.** So the
   setup screen keeps working while the backend is refusing password-only
   sessions.

A token with no `aal` claim is treated as `aal1`. That is what Supabase
documents, and it is also the safe reading: the alternative would let an
older token bypass the check entirely.

The frontend blocks on exactly one state — `currentLevel: aal1` with
`nextLevel: aal2`, which Supabase documents as "enrolled but not verified in
this session". Having no factor, and failing to determine the state at all,
both fall through to the backend. A network blip must not present as a
locked account.

**Rollout order, which is the whole point of the flag:** ship the enrolment
UI with enforcement off → both people enrol → then set `REQUIRE_MFA=true`.
Reversed, it locks out whoever hasn't enrolled, including the person who
would have to fix it.

## Rejected

**Enforcing immediately, without the flag.** One deploy, no two-step
rollout. Rejected because the deploy that turns it on is the deploy that
locks out everyone who hasn't enrolled — and at that moment nobody can
reach the screen that fixes it. The flag exists so the enforcement switch
is separate from the code that implements it.

**Applying the check to each router explicitly.** More visible at each call
site. Rejected because a security control applied by editing 22 files has a
hole in it the day someone adds the 23rd, and the hole is silent.

**Gating `/auth/me` too, for consistency.** Rejected: it creates exactly the
chicken-and-egg the flag was meant to avoid. The endpoint returns the
caller's own profile to an already-authenticated caller, which is a small
thing to expose at aal1 compared to an app nobody can enrol into.

**Requiring MFA only for accounts that have it** (the pattern Supabase shows
for RLS — accept `aal1` for users with no factor, require `aal2` for the
rest). Tempting, and it cannot lock anyone out. Rejected as the *enforced*
state because it makes the protection optional in practice: an attacker with
a stolen password for an account that never enrolled is unaffected, and
that's the account most likely to have a weak password. It is, however,
effectively what the frontend does while `REQUIRE_MFA` is off — which is the
rollout window, not the destination.

**SMS as a second factor.** Rejected: Supabase gates it behind the Pro plan,
and SIM-swap makes it the weakest of the options anyway.

**Waiting until the shop is bigger.** Rejected on Erik's own reasoning. The
work is the same size now as later, and later it has to be coordinated
around a person who is using the tool daily.

## What would reverse this

- Supabase replacing the `aal` claim, or changing what a missing claim
  means. The backend reads the claim in exactly one place for this reason.
- Moving off Supabase Auth entirely, which would make the enrolment flow
  somebody else's API.
- Patti finding the code step intolerable in daily use. That is a real
  possibility worth listening to — the answer would be longer sessions, not
  dropping the factor.

## Status of the rollout

`REQUIRE_MFA` is **off**. The enrolment UI is live in Settings. Nothing is
enforced until both people have enrolled and the flag is set in Render.
