# ADR-0026: A valid Supabase login is not an authorization

- **Date:** 2027-01-01
- **Status:** Accepted
- **Decided by:** Erik, reviewing login security ahead of Patti's real data

## Context

Erik raised login security as a thing to get ahead of, given the current rise
in credential attacks — "better to be prepared than surprised". Reviewing the
code found something live rather than theoretical.

`get_current_user` provisioned a profile for **any** valid Supabase token:

```python
profile = db.get(Profile, user_uuid)
if profile is None:
    profile = Profile(id=user_uuid, email=email or "unknown@example.com")
```

No allowlist, no approval, no check on *which* Supabase user this was. So the
entire gate on who could use the back office was one setting in the Supabase
dashboard — **"Allow new users to sign up"** — and a screenshot confirmed it
was **on**. It ships on by default.

Anyone who signed up to the project therefore got the full back office:
every product, every supplier price, the whole inventory, and the bulk purge
([ADR-0013](0013-bulk-delete-is-a-purge.md)) that can delete it. Email
confirmation was on, which means an attacker needed a working inbox — not a
barrier.

Worse, the project believed it was protected. `ALLOW_PUBLIC_SIGNUP` was
documented in **four places** — the README twice, the technical design, the
deployment guide — as the flag keeping signup closed, and the MVP
self-audit listed "no public self-signup" under things confirmed absent. The
setting existed in `config.py`. **Nothing read it.** It had never done
anything.

## Decision

Separate authentication from authorization, and say so in the one place that
decides.

- A first-time sign-in is admitted only if its address is in
  `ALLOWED_USER_EMAILS`, compared case-insensitively.
- `ALLOW_PUBLIC_SIGNUP` now means what it always claimed: true restores the
  old any-account behaviour, as a development escape hatch. Default false.
- An **existing profile is always admitted**, without consulting the
  allowlist at all.
- The refusal is **403, not 401**, and says the sign-in worked but the
  address is not authorized.
- Refusals are logged with the address.

The Supabase toggle is turned off as well. The allowlist is the second lock,
not a reason to leave the first one open.

## Rejected

| Option | Why not |
|---|---|
| Just turn off the Supabase toggle | Fixes today and depends forever on a dashboard setting nobody will re-check. It was already wrong once; the app should not be defenceless when it is wrong again. |
| Require a pre-existing profile row, with no allowlist | Fails closed, but adding a person means a hand-written database INSERT against the live database. Too sharp an operation for routine use. |
| A roles/permissions system | A much larger change, and not what this gap is. Who may enter is a different question from what they may do once in — see [ADR-0002](0002-supabase-auth-single-role.md), still standing. |
| Fail closed for everyone when the allowlist is empty | Correct in the abstract and unsafe here: one mistyped Render environment variable locks Patti out of her own shop with no way back in. |
| 401 instead of 403 | Tells a legitimate new user their password failed, so they retry it forever. The password was fine. |

## Consequences

**The allowlist cannot lock out an existing user.** That property is what made
this safe to deploy without a staging environment, and it is pinned by a test
named for it. The cost is that anyone who already signed up during the open
window is grandfathered — so the Supabase user list and the `profiles` table
both need checking once for accounts nobody recognises.

`ALLOWED_USER_EMAILS` must be set in Render as well as locally, or the next
new person cannot get in. Existing users are unaffected, so a forgotten
deploy variable is a quiet problem rather than an outage.

Adding a person is now two steps: create the Supabase user, add the address.
With two users that is the right weight.

The gate is mutation-tested: removing it fails three tests.

## What would reverse this

Nothing. If roles arrive later they sit on top of this, not instead of it —
this decides who enters, roles decide what they may do.

## Follow-on

This closes the hole but does nothing about a **stolen password** for an
address that *is* on the list. That is MFA, which is the next piece of work:
TOTP is enabled at the Supabase project level but no user is enrolled, and
nothing in this code inspects the token's `aal` claim, so a password alone
still produces a token this app accepts.

---

## Addendum — 2027-01-02: why this is not redundant with the Supabase user list

*Added after deployment, in Erik's words on reviewing the live configuration.
The decision above is unchanged; this records the threat model more precisely
than the Context did.*

> The allow-list is redundant to Supabase's user list. It protects from a case
> where someone is allowed through (or **around**) Supabase that we don't
> expect.

That is the better statement of it, and "around" is the load-bearing word.
The overlap is real but shallow: both controls answer *who may sign in*, and
they fail independently.

The Supabase **"Allow new users to sign up"** toggle governs only the public
path. It does not govern:

- **The Admin API.** A `service_role` key mints confirmed users directly,
  ignoring the toggle. That key is used nowhere in this codebase — the only
  mention is the deployment guide warning never to use it — but it exists in
  the project, and anyone holding it can create an account the toggle will
  never see.
- **Invites**, which also bypass it.
- **A provider enabled later.** Turning on Google sign-in would admit any
  Google account, governed by that same single switch.

So the argument for keeping both is not that either is insufficient. It is
that the toggle is one setting in a third-party dashboard nobody audits,
which **ships on by default** and was found on, while the allowlist lives in
Render's environment — a different system with a different change process.
Two unrelated things have to be wrong at once.

What the allowlist is **not** covering, checked rather than assumed:

- **The storefront.** It authenticates with its own API keys
  (`require_api_client_kind`), not Supabase identity — see
  [ADR-0017](0017-storefront-api-is-a-separate-face.md). It does not draw on
  the same user pool, so there is no gap there for the allowlist to close.
- **A leaked password for a listed address.** Neither control helps. That is
  [ADR-0027](0027-a-password-is-one-lock-not-two.md), which has since landed —
  the follow-on above is done, though enforcement stays off until both people
  have enrolled.

The honest cost is unchanged and worth restating: the allowlist is the thing
that makes an unexpected first sign-in fail, which is baffling if you have
forgotten it exists. That is now survivable rather than mysterious, since a
refusal renders a readable screen instead of a shell that never finishes
loading.
