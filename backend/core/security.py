"""Authentication & authorization for Round 1.

Production will use OAuth2/JWT + refresh tokens. For the skeleton we keep the
security boundary explicit (every query is user-scoped) but authenticate with a
static dev token so the project runs without an identity provider.
"""

from __future__ import annotations

from fastapi import Depends, Header, HTTPException, status

from backend.core.config import settings


def get_current_user_id(
    authorization: str | None = Header(default=None),
    x_user_id: str | None = Header(default=None),
) -> str:
    """Resolve the authenticated user id.

    Accepts `Authorization: Bearer <token>` or a direct `X-User-Id` header for
    convenience during development. The token is validated against
    `DEV_AUTH_TOKEN`; the user id defaults to `DEV_USER_ID`.
    """
    token = None
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()

    if token is not None and token != settings.dev_auth_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

    user_id = x_user_id or settings.dev_user_id
    return user_id
