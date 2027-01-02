#!/usr/bin/env python
"""Break glass: remove someone's two-step sign-in factor.

For the one situation the app cannot fix itself — a lost, wiped or replaced
phone. The person is challenged for a code, cannot produce one, and is shut
out of the shop with no way back in. Supabase issues no recovery codes for
project users (its "lost MFA device" guide covers the Supabase *dashboard*
account, not ours), so this script is the recovery path.

    cd backend
    SUPABASE_SERVICE_ROLE_KEY=... ./.venv/bin/python scripts/clear_mfa_factor.py patti@example.com

Afterwards that person signs in with their password alone and enrols again
from Settings. Deleting a factor also drops any live aal2 session back to
aal1, so a session opened by an attacker who had the code does not survive.

## About the key

This needs the Supabase `service_role` key, which bypasses every row-level
rule in the project and can mint users. It is the only place in this
codebase that uses it, deliberately:

  * Pass it on the command line for the one run, as above. Do NOT put it in
    backend/.env, and do NOT add it to Render — nothing that runs
    unattended should be able to do this.
  * Get it from Supabase: Project Settings -> API -> service_role.
  * It is read from the environment and never written anywhere.

See docs/decisions/0028-break-glass-for-a-lost-authenticator.md.
"""

from __future__ import annotations

import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

# Standard library only, on purpose. This is the script you run when
# something is already wrong; it should not be able to fail because a
# dependency drifted.
TIMEOUT = 30


def fail(message: str) -> None:
    print(f"\n  {message}\n", file=sys.stderr)
    raise SystemExit(1)


def call(method: str, path: str, base: str, key: str) -> Any:
    request = urllib.request.Request(
        f"{base}/auth/v1{path}",
        method=method,
        headers={"apikey": key, "Authorization": f"Bearer {key}"},
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            body = response.read().decode() or "{}"
    except urllib.error.HTTPError as err:
        detail = err.read().decode()[:300]
        if err.code in (401, 403):
            fail(
                f"Supabase refused the key ({err.code}). This needs the "
                f"service_role key, not the anon key.\n  {detail}"
            )
        fail(f"Supabase returned {err.code} for {method} {path}\n  {detail}")
    except urllib.error.URLError as err:
        fail(f"Couldn't reach {base}: {err.reason}")

    import json

    return json.loads(body)


def main() -> None:
    if len(sys.argv) != 2:
        fail("Usage: clear_mfa_factor.py <email>")
    email = sys.argv[1].strip().lower()

    key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "").strip()
    if not key:
        fail(
            "SUPABASE_SERVICE_ROLE_KEY is not set.\n"
            "  Get it from Supabase: Project Settings -> API -> service_role,\n"
            "  and pass it for this one run:\n\n"
            "    SUPABASE_SERVICE_ROLE_KEY=... ./.venv/bin/python "
            "scripts/clear_mfa_factor.py <email>"
        )

    # Read SUPABASE_URL from the environment or .env, whichever is there.
    base = os.environ.get("SUPABASE_URL", "").strip()
    if not base:
        try:
            from dotenv import dotenv_values

            base = (dotenv_values(".env").get("SUPABASE_URL") or "").strip()
        except ImportError:
            pass
    if not base:
        fail("SUPABASE_URL is not set, and no .env here has it. Run this from backend/.")
    base = base.rstrip("/")

    print(f"\nLooking up {email} at {base} ...")
    found = call("GET", f"/admin/users?{urllib.parse.urlencode({'email': email})}", base, key)
    # The admin endpoint filters loosely, so match the address exactly rather
    # than trusting the first row back.
    users = [u for u in (found.get("users") or []) if (u.get("email") or "").lower() == email]
    if not users:
        fail(f"No Supabase user with the address {email}.")
    if len(users) > 1:
        fail(f"{len(users)} users share that address. Sort that out in the dashboard first.")
    user = users[0]
    user_id = user["id"]

    # GoTrue has returned both {"factors": [...]} and a bare list across
    # versions, so accept either rather than depend on which one today's
    # project serves.
    raw = call("GET", f"/admin/users/{user_id}/factors", base, key)
    factors = (raw.get("factors") if isinstance(raw, dict) else raw) or []
    if not factors:
        print(f"\n  {email} has no factors enrolled. Nothing to remove.")
        print("  If they still can't get in, the problem is something else.\n")
        return

    print(f"\n{email} ({user_id}) has {len(factors)} factor(s):\n")
    for i, f in enumerate(factors, 1):
        print(
            f"  {i}. {f.get('friendly_name') or '(unnamed)'} "
            f"— {f.get('factor_type')}, {f.get('status')}, added {(f.get('created_at') or '?')[:10]}"
        )

    print(
        "\nRemoving these lets them sign in with their password alone until they\n"
        "enrol again. Only do this when you have confirmed who you are talking to."
    )
    if input(f"\nRemove all {len(factors)} and let {email} back in? [type yes] ").strip() != "yes":
        print("\n  Nothing changed.\n")
        return

    for f in factors:
        call("DELETE", f"/admin/users/{user_id}/factors/{f['id']}", base, key)
        print(f"  removed {f.get('friendly_name') or f['id']}")

    print(
        f"\n  Done. {email} signs in with their password, then re-enrols under\n"
        f"  Settings -> Two-step sign-in. Check that they do.\n"
    )


if __name__ == "__main__":
    main()
