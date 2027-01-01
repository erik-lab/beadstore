import uuid
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from tests.conftest import make_expired_token, make_token


def test_health_is_public(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_health_supports_head(client):
    """Render's platform health check sends HEAD, not GET, before it will
    route any real traffic to the instance -- a 405 here made Render treat
    the whole service as unhealthy in production, well before browsers ever
    saw a real request."""
    resp = client.head("/health")
    assert resp.status_code == 200


def test_protected_route_requires_auth(client):
    resp = client.get("/api/v1/vendors")
    assert resp.status_code == 401


def test_me_creates_profile_on_first_login(client):
    token = make_token(email="erik@example.com")
    resp = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    assert resp.json()["email"] == "erik@example.com"


def test_expired_token_is_rejected(client):
    token = make_expired_token()
    resp = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 401


def test_invalid_token_is_rejected(client):
    resp = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer not-a-real-token"})
    assert resp.status_code == 401


def test_asymmetric_jwt_verified_via_jwks(client, monkeypatch):
    """Supabase projects migrated to 'JWT Signing Keys' issue ES256-signed tokens
    verified via the project's JWKS endpoint, instead of the legacy HS256 shared
    secret. The backend must support both, dispatching on the token's own 'alg'
    header."""
    from cryptography.hazmat.primitives.asymmetric import ec

    from app.core import security

    private_key = ec.generate_private_key(ec.SECP256R1())
    public_key = private_key.public_key()

    user_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc)
    token = jwt.encode(
        {
            "sub": user_id,
            "email": "erik@example.com",
            "aud": "authenticated",
            "exp": now + timedelta(hours=1),
        },
        private_key,
        algorithm="ES256",
    )

    class FakeSigningKey:
        key = public_key

    class FakeJWKClient:
        def get_signing_key_from_jwt(self, token):
            return FakeSigningKey()

    monkeypatch.setattr(security, "_get_jwks_client", lambda: FakeJWKClient())

    resp = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    assert resp.json()["email"] == "erik@example.com"


def test_me_defaults_to_system_theme_and_no_avatar(client):
    token = make_token(email="erik@example.com")
    resp = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["theme"] == "system"
    assert body["avatar_data_url"] is None


def test_patch_me_updates_theme_and_avatar(client):
    token = make_token(email="erik@example.com")
    headers = {"Authorization": f"Bearer {token}"}
    client.get("/api/v1/auth/me", headers=headers)  # create the profile first

    resp = client.patch(
        "/api/v1/auth/me",
        headers=headers,
        json={"theme": "dark", "avatar_data_url": "data:image/png;base64,abc123"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["theme"] == "dark"
    assert body["avatar_data_url"] == "data:image/png;base64,abc123"

    # Persisted, not just echoed back.
    resp = client.get("/api/v1/auth/me", headers=headers)
    assert resp.json()["theme"] == "dark"
    assert resp.json()["avatar_data_url"] == "data:image/png;base64,abc123"


def test_patch_me_partial_update_leaves_other_fields_alone(client):
    token = make_token(email="erik@example.com")
    headers = {"Authorization": f"Bearer {token}"}
    client.get("/api/v1/auth/me", headers=headers)
    client.patch("/api/v1/auth/me", headers=headers, json={"theme": "light"})

    resp = client.patch(
        "/api/v1/auth/me", headers=headers, json={"avatar_data_url": "data:image/png;base64,zzz"}
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["theme"] == "light"
    assert body["avatar_data_url"] == "data:image/png;base64,zzz"


def test_patch_me_rejects_invalid_theme(client):
    token = make_token(email="erik@example.com")
    headers = {"Authorization": f"Bearer {token}"}
    client.get("/api/v1/auth/me", headers=headers)

    resp = client.patch("/api/v1/auth/me", headers=headers, json={"theme": "solarized"})
    assert resp.status_code == 422


def test_patch_me_requires_auth(client):
    resp = client.patch("/api/v1/auth/me", json={"theme": "dark"})
    assert resp.status_code == 401


def test_concurrent_first_login_does_not_500(client, monkeypatch):
    """Two requests racing to auto-create the same first-time profile (e.g. React
    firing duplicate requests on initial mount) must not surface as a crash — the
    loser of the race should transparently pick up the row the winner created."""
    from app.models.profile import Profile

    user_id = str(uuid.uuid4())
    token = make_token(user_id=user_id, email="patti@example.com")

    original_commit = Session.commit
    calls = {"count": 0}

    def flaky_commit(self, *args, **kwargs):
        calls["count"] += 1
        if calls["count"] == 1:
            # Simulate another request's concurrent insert winning the race.
            self.rollback()
            with_conflicting = Session(bind=self.get_bind())
            with_conflicting.add(Profile(id=uuid.UUID(user_id), email="patti@example.com"))
            with_conflicting.commit()
            with_conflicting.close()
            raise IntegrityError("insert", {}, Exception("UNIQUE constraint failed"))
        return original_commit(self)

    monkeypatch.setattr(Session, "commit", flaky_commit)

    resp = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    assert resp.json()["email"] == "patti@example.com"


# --- Who may use the back office -----------------------------------------
# Authenticating against Supabase and being allowed into this app are two
# different things. They were the same thing until the project's "Allow new
# users to sign up" toggle was found switched on, which meant a stranger who
# signed up was provisioned a profile on sight and could read and delete the
# shop's entire inventory. See docs/decisions/0026-a-valid-login-is-not-an-
# authorization.md.


@pytest.fixture()
def gated(monkeypatch):
    """Close the gate conftest opens for the rest of the suite."""
    from app.core.security import settings as security_settings

    monkeypatch.setattr(security_settings, "allow_public_signup", False)
    monkeypatch.setattr(security_settings, "allowed_user_emails", "patti@example.com, erik@example.com")
    return security_settings


def _me(client, email):
    return client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {make_token(email=email)}"})


def test_an_unlisted_account_is_refused_even_with_a_valid_token(client, gated):
    resp = _me(client, "stranger@example.com")
    assert resp.status_code == 403
    assert "isn't authorized" in resp.json()["detail"]


def test_an_unlisted_account_creates_no_profile(client, gated, db_session):
    """The refusal has to happen before provisioning, or a rejected stranger
    is quietly grandfathered in by the existing-profile rule below."""
    from app.models.profile import Profile

    _me(client, "stranger@example.com")
    assert db_session.query(Profile).filter(Profile.email == "stranger@example.com").count() == 0


def test_a_listed_account_is_admitted(client, gated):
    resp = _me(client, "patti@example.com")
    assert resp.status_code == 200
    assert resp.json()["email"] == "patti@example.com"


def test_the_allowlist_ignores_capitalisation(client, gated):
    """Supabase lowercases addresses, but the allowlist is typed by hand into
    Render's environment, so it must not matter how it was typed."""
    assert _me(client, "PATTI@example.com").status_code == 200


def test_an_existing_user_is_never_locked_out_by_the_allowlist(client, gated, db_session):
    """The property that makes this safe to deploy: a mistyped or empty
    allowlist cannot shut out someone already using the app."""
    from app.models.profile import Profile

    user_id = uuid.uuid4()
    db_session.add(Profile(id=user_id, email="already.here@example.com"))
    db_session.commit()

    token = make_token(user_id=str(user_id), email="already.here@example.com")
    resp = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200


def test_an_empty_allowlist_refuses_rather_than_admits(client, monkeypatch):
    """Fails closed. An unset environment variable must not mean 'anyone'."""
    from app.core.security import settings as security_settings

    monkeypatch.setattr(security_settings, "allow_public_signup", False)
    monkeypatch.setattr(security_settings, "allowed_user_emails", "")
    assert _me(client, "anyone@example.com").status_code == 403


def test_public_signup_reopens_the_gate(client, monkeypatch):
    """The documented escape hatch, for development. Until now the flag was
    read nowhere at all despite being documented in four places as the thing
    that kept signup closed."""
    from app.core.security import settings as security_settings

    monkeypatch.setattr(security_settings, "allow_public_signup", True)
    monkeypatch.setattr(security_settings, "allowed_user_emails", "")
    assert _me(client, "anyone@example.com").status_code == 200


# --- Requiring a second factor -------------------------------------------
# The allowlist in ADR-0026 decides who may enter; it does nothing about a
# stolen password for an address that is on it. This is that second lock.
# See docs/decisions/0027-require-a-second-factor.md.


@pytest.fixture()
def mfa_required(monkeypatch):
    from app.core.security import settings as security_settings

    monkeypatch.setattr(security_settings, "require_mfa", True)
    return security_settings


def _vendors(client, **token_kwargs):
    token = make_token(**token_kwargs)
    return client.get("/api/v1/vendors", headers={"Authorization": f"Bearer {token}"})


def test_a_password_only_session_is_refused_when_mfa_is_required(client, mfa_required):
    resp = _vendors(client, aal="aal1")
    assert resp.status_code == 403
    assert "second factor" in resp.json()["detail"]


def test_a_token_with_no_aal_claim_counts_as_password_only(client, mfa_required):
    """Supabase documents a missing aal claim as aal1. Reading it as anything
    else would let an older token bypass the whole check."""
    assert _vendors(client).status_code == 403


def test_a_second_factor_session_is_admitted(client, mfa_required):
    assert _vendors(client, aal="aal2").status_code == 200


def test_nothing_changes_while_mfa_is_switched_off(client):
    """The rollout depends on this: the flag ships off, both people enrol,
    and only then is it turned on."""
    assert _vendors(client, aal="aal1").status_code == 200
    assert _vendors(client).status_code == 200


def test_auth_me_stays_reachable_without_a_second_factor(client, mfa_required):
    """The chicken-and-egg guard. /auth/me is how the frontend discovers a
    factor is needed, so gating it would leave anyone who hasn't enrolled
    unable to load the app far enough to enrol."""
    token = make_token(email="patti@example.com", aal="aal1")
    resp = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    assert resp.json()["mfa_required"] is True
    assert resp.json()["mfa_satisfied"] is False


def test_auth_me_reports_a_satisfied_session(client, mfa_required):
    token = make_token(email="patti@example.com", aal="aal2")
    body = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).json()
    assert body["mfa_required"] is True
    assert body["mfa_satisfied"] is True
