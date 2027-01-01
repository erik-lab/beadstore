import logging
import uuid
from datetime import datetime, timezone

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import APIKeyHeader, HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWKClient
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.api_keys import hash_api_key
from app.core.config import get_settings
from app.core.db import get_db
from app.models.api_client import ApiClient
from app.models.enums import ApiClientKind, ApiClientStatus
from app.models.profile import Profile

logger = logging.getLogger(__name__)
settings = get_settings()
bearer_scheme = HTTPBearer(auto_error=False)
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

# Supabase projects migrated to the newer "JWT Signing Keys" system issue
# asymmetric-signed tokens (ES256/RS256), verified via the project's JWKS
# endpoint. Older/unmigrated projects (and our own test suite) still use a
# shared HS256 secret. We support both, keyed off the token's own "alg"
# header, and cache the JWKS client per JWKS URL (PyJWKClient itself caches
# fetched keys so this doesn't hit the network on every request).
_jwks_clients: dict[str, PyJWKClient] = {}


def _get_jwks_client() -> PyJWKClient:
    jwks_url = f"{settings.supabase_url.rstrip('/')}/auth/v1/.well-known/jwks.json"
    client = _jwks_clients.get(jwks_url)
    if client is None:
        client = PyJWKClient(jwks_url)
        _jwks_clients[jwks_url] = client
    return client


class CurrentUser:
    def __init__(self, user_id: str, email: str | None, aal: str = "aal1"):
        self.id = user_id
        self.email = email
        # Supabase's Authenticator Assurance Level: "aal1" is a password
        # alone, "aal2" means a second factor was verified this session. A
        # token carrying no `aal` claim is aal1 by definition, per Supabase's
        # docs, so the default here is the safe reading rather than a guess.
        self.aal = aal

    @property
    def has_second_factor(self) -> bool:
        return self.aal == "aal2"


def decode_supabase_jwt(token: str) -> dict:
    try:
        header = jwt.get_unverified_header(token)
        alg = header.get("alg", "HS256")

        if alg == "HS256":
            return jwt.decode(
                token,
                settings.supabase_jwt_secret,
                algorithms=["HS256"],
                audience=settings.supabase_jwt_audience,
            )

        signing_key = _get_jwks_client().get_signing_key_from_jwt(token)
        return jwt.decode(
            token,
            signing_key.key,
            algorithms=[alg],
            audience=settings.supabase_jwt_audience,
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token has expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication token")
    except jwt.PyJWKClientError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication token")


def _permitted_to_sign_in(email: str | None) -> bool:
    """Whether a Supabase account with no profile here may be admitted.

    Authenticating against Supabase and being allowed into this back office
    are two different things, and this function is the only place that says
    so. Before it existed, any valid token provisioned a profile on sight, so
    the entire gate was the project's "Allow new users to sign up" toggle —
    which was on. A stranger who signed up could see and delete the shop's
    whole inventory.

    Callers only reach here when the user has no profile yet. Anyone who
    already has one is admitted without consulting this, which is deliberate:
    an allowlist mistyped in Render's environment must not be able to lock
    Patti out of her own app at 9pm.
    """
    if settings.allow_public_signup:
        return True
    return bool(email) and email.strip().lower() in settings.allowed_user_email_set


def get_current_user_any_factor(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> CurrentUser:
    """Resolve the caller without asking whether they have a second factor.

    Only /auth/me should depend on this. Everything else goes through
    get_current_user below, which adds the MFA check.
    """
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = decode_supabase_jwt(credentials.credentials)
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token missing subject")

    email = payload.get("email")
    user_uuid = uuid.UUID(user_id)

    profile = db.get(Profile, user_uuid)
    if profile is None:
        if not _permitted_to_sign_in(email):
            # 403, not 401: the token is valid and the sign-in worked. What
            # failed is authorization for this particular app, and saying so
            # plainly is what stops a legitimate new user retrying their
            # password forever. It tells an attacker only that an allowlist
            # exists, which is not worth hiding.
            logger.warning("Refused an unlisted account: %s (user %s)", email or "no email", user_uuid)
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    "This account isn't authorized for Patti Back Office. "
                    "Signing in worked, but the address has to be added first."
                ),
            )
        profile = Profile(id=user_uuid, email=email or "unknown@example.com")
        db.add(profile)
        try:
            db.commit()
        except IntegrityError:
            # Another concurrent request for the same first-time user created the
            # profile row first (e.g. two requests firing together on initial page
            # load). Discard our insert and use the row that won the race.
            db.rollback()
            profile = db.get(Profile, user_uuid)
    elif email and profile.email != email:
        profile.email = email
        db.commit()

    # Stamp this request's actor onto the session so the audit-trail flush
    # listener (app/models/audit_log.py) can attribute any writes made
    # later in this same request without threading a user param through
    # every router. Safe because `db` is cached per-request by FastAPI's
    # dependency injection — the same Session instance is handed to every
    # dependent, including the route handler's own `db` parameter.
    db.info["actor_id"] = user_uuid
    db.info["actor_email"] = profile.email

    return CurrentUser(user_id=user_id, email=profile.email, aal=payload.get("aal") or "aal1")


def get_current_user(current_user: CurrentUser = Depends(get_current_user_any_factor)) -> CurrentUser:
    """The caller, required to have a second factor when the shop demands one.

    This is deliberately the name the 22 existing routers already depend on,
    rather than a new one they would each have to be switched to. A security
    control applied by editing 22 files is a security control with a hole in
    it the day someone adds the 23rd; this way a new router is protected by
    writing the same line everything else already writes, and opting *out*
    is what takes a deliberate act.

    Password-only access is exactly what the allowlist cannot help with — see
    docs/decisions/0026. A stolen password for a listed address walks in.
    """
    if settings.require_mfa and not current_user.has_second_factor:
        logger.warning("Refused a password-only session for %s", current_user.email)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "This shop requires a second factor. Finish signing in with your "
                "authenticator app, or set one up in Settings."
            ),
        )
    return current_user


# --- Non-human API credentials (storefront app, Etsy integration) ---------
# Parallel to CurrentUser/get_current_user above, but for callers that
# aren't a Supabase-authenticated staff login — see
# docs/design/api-tiers-work-plan.md. Not wired into any business router
# yet; only the /api-clients/whoami diagnostic endpoint uses it so far.


def get_api_client(
    api_key: str | None = Depends(api_key_header),
    db: Session = Depends(get_db),
) -> ApiClient:
    if api_key is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing X-API-Key header")

    client = db.query(ApiClient).filter(ApiClient.api_key_hash == hash_api_key(api_key)).first()
    if client is None or client.status != ApiClientStatus.active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or revoked API key")

    client.last_used_at = datetime.now(timezone.utc)
    db.commit()
    return client


def require_api_client_kind(kind: ApiClientKind):
    """Factory for scoping an endpoint to one face of the API, e.g.
    Depends(require_api_client_kind(ApiClientKind.storefront)) so a storefront
    key can't call an Etsy-only endpoint and vice versa.
    """

    def _check(client: ApiClient = Depends(get_api_client)) -> ApiClient:
        if client.kind != kind:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"This endpoint requires an API client of kind '{kind.value}'",
            )
        return client

    return _check
