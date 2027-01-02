# ADR-0028: Break glass for a lost authenticator

- **Date:** 2027-01-02
- **Status:** Accepted
- **Decided by:** Erik, on finding there was no recovery path before Patti enrolled
- **Follows:** [ADR-0027](0027-a-password-is-one-lock-not-two.md)

## Context

ADR-0027 added a second lock and was careful about not locking anyone out
*during rollout*. It said nothing about the lockout that happens afterwards,
in normal operation, when a phone is lost, wiped, replaced or simply has the
authenticator app deleted.

Supabase does not cover this for project users. Its "lost MFA device" guide
is about the **Supabase dashboard account**, and says so: *"This guide covers
MFA on your Supabase account. To set up MFA for the users of your own
project, see Multi-factor authentication."* There are no recovery codes for
the people who use our app.

So the position before this ADR was: Patti loses her phone, the app
challenges her for a code she cannot produce, and the owner of the shop is
locked out of her own inventory with no way back in. The no-lockout property
from [ADR-0026](0026-a-valid-login-is-not-an-authorization.md) does not help
— that only governs profile provisioning.

The one documented way back is the Supabase admin API:

```
DELETE /auth/v1/admin/users/{user_id}/factors/{factor_id}
```

which requires the `service_role` key — the key the deployment guide says
never to use, and which appears nowhere else in this codebase.

## Decision

Add `backend/scripts/clear_mfa_factor.py`, a break-glass script that looks up
a user by email, lists their factors, and deletes them after a typed
confirmation. Accept `service_role` in this one narrow place.

The key is **passed on the command line for a single run**:

```bash
SUPABASE_SERVICE_ROLE_KEY=... ./.venv/bin/python scripts/clear_mfa_factor.py patti@example.com
```

It is deliberately **not** in `backend/.env` and **not** in Render. Nothing
that runs unattended should be able to strip someone's second factor. The
blast radius of that key is the whole project — it bypasses every row-level
rule and can mint users — so the thing that limits it is that it exists only
in a shell history for the minutes it takes to use.

The script is standard-library only. It is what you run when something is
already wrong; it should not be able to fail because a dependency drifted.

Three properties worth keeping:

- **Exact email match.** The admin endpoint filters loosely; `patti@example.com`
  must not match `patti@example.com.au`. Matching is case-insensitive, as the
  allowlist is.
- **A typed `yes`**, not a keypress. This is a destructive security operation
  performed under pressure, usually while talking to someone on the phone.
- **It names the human check it cannot do**: *"Only do this when you have
  confirmed who you are talking to."* A script cannot tell whether the person
  asking is Patti or someone who has learned Patti is locked out.

Deleting a factor also drops any live `aal2` session back to `aal1`, so a
session held by whoever had the stolen code does not outlive the reset.

## Rejected

| Option | Why not |
|---|---|
| Recovery codes of our own | Means generating, storing and verifying a second secret per user, i.e. building the thing TOTP already is, badly. Supabase has no hook to slot them into its challenge flow, so they would have to bypass it. |
| `service_role` in Render so recovery is a deploy away | Turns "remove someone's second factor" into something the running web app can do. The entire value of the factor is that the server cannot be talked into skipping it. |
| `service_role` in `backend/.env` | Persists the most dangerous key in the project on a laptop, permanently, for an operation needed maybe once. |
| An admin screen in the app | Same objection as Render, plus it would be reachable by whoever is already signed in — which in a lockout is precisely nobody. |
| Require two factors per person instead | Helps, costs nothing, and is worth doing anyway — but it is mitigation, not recovery. Both devices can be lost in the same bag. |
| Rely on the Supabase dashboard UI | Might work; not verified, and undocumented behaviour is a bad thing to depend on at the moment you need it. The admin API is documented. |

## Consequences

The `service_role` key now has a legitimate use, which means the blanket
"never use this key" in the deployment guide needed qualifying rather than
repeating. It is still never used by anything that runs on its own.

Recovery requires Erik. Patti cannot unlock herself, by design — the person
who can remove a factor must be someone who can verify identity out of band.
With two people who know each other that is the right weight; with twenty it
would not be.

The script is untested against the real Supabase API. It was exercised end to
end against a stub speaking the same endpoints — wrong key, unknown address,
near-miss address, declining the prompt, deleting, and re-running to find
nothing left — and the endpoint paths were read out of the installed
`@supabase/auth-js` source rather than recalled. But the first real run will
be during an actual lockout, which is the worst time to discover a mistake.
**Worth one rehearsal**: enrol a throwaway factor, clear it with the script,
re-enrol.

## What would reverse this

- Supabase shipping recovery codes for project users. Then this becomes
  dead code and should go.
- The shop growing past the point where one person can vouch for another by
  recognising their voice. Then this needs to become a real support flow
  with an audit trail, not a script.
