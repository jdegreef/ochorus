"""Sign in with Apple, server side: revoke the app's access to a reader's Apple
ID when their account is deleted (App Store account-deletion rules; Apple's
TN3194, "Handling account deletions and revoking tokens for Sign in with
Apple").

Nothing from Apple is stored. The iPhone app asks the reader to confirm with
Apple once more, which yields a fresh one-time authorization code (good for
about five minutes); this trades it at ``/auth/token`` for a refresh token and
revokes that at ``/auth/revoke`` straight away. Both calls authenticate with a
short-lived client secret: a JWT signed (ES256) with the team's Sign in with
Apple key.

Unconfigured (local, tests, or before the founder adds the key) it does
nothing and says so: the caller deletes the account anyway.
"""

from __future__ import annotations

import logging
import time

import jwt
import requests
from django.conf import settings

logger = logging.getLogger(__name__)

APPLE_ORIGIN = "https://appleid.apple.com"
_TIMEOUT = 8


class AppleRevokeError(Exception):
    """Apple refused or failed the token exchange or the revocation."""


def is_configured() -> bool:
    return bool(
        settings.APPLE_TEAM_ID
        and settings.APPLE_KEY_ID
        and settings.APPLE_PRIVATE_KEY
        and settings.APPLE_CLIENT_ID
    )


def _client_secret() -> str:
    """The client secret Apple's REST API takes: a JWT, signed with the Sign in
    with Apple key, naming the team (``iss``) and the app (``sub``). Five
    minutes is plenty for the two calls it is made for."""
    now = int(time.time())
    # A key pasted into an env var often arrives with literal "\n"s.
    key = settings.APPLE_PRIVATE_KEY.replace("\\n", "\n")
    return jwt.encode(
        {
            "iss": settings.APPLE_TEAM_ID,
            "iat": now,
            "exp": now + 300,
            "aud": APPLE_ORIGIN,
            "sub": settings.APPLE_CLIENT_ID,
        },
        key,
        algorithm="ES256",
        headers={"kid": settings.APPLE_KEY_ID},
    )


def revoke_authorization_code(code: str) -> bool:
    """Trade ``code`` for a refresh token and revoke it, which removes Ochorus
    from the reader's Apple ID ("Sign in with Apple" list).

    Returns ``False`` when Apple isn't configured here; raises
    :class:`AppleRevokeError` when Apple refuses or can't be reached.
    """
    if not is_configured():
        return False
    try:
        secret = _client_secret()
    except (jwt.PyJWTError, ValueError, TypeError) as exc:
        # A malformed APPLE_PRIVATE_KEY: a setup problem, not the reader's.
        raise AppleRevokeError(f"Couldn't sign the client secret: {exc}") from exc
    client = {"client_id": settings.APPLE_CLIENT_ID, "client_secret": secret}
    try:
        resp = requests.post(
            f"{APPLE_ORIGIN}/auth/token",
            data={**client, "code": code, "grant_type": "authorization_code"},
            timeout=_TIMEOUT,
        )
        if not resp.ok:
            raise AppleRevokeError(f"Apple /auth/token answered {resp.status_code}")
        body = resp.json()
        token, hint = body.get("refresh_token"), "refresh_token"
        if not token:
            token, hint = body.get("access_token"), "access_token"
        if not token:
            raise AppleRevokeError("Apple /auth/token returned no token")
        resp = requests.post(
            f"{APPLE_ORIGIN}/auth/revoke",
            data={**client, "token": token, "token_type_hint": hint},
            timeout=_TIMEOUT,
        )
    except (requests.RequestException, ValueError) as exc:
        raise AppleRevokeError(str(exc)) from exc
    if not resp.ok:
        raise AppleRevokeError(f"Apple /auth/revoke answered {resp.status_code}")
    return True
