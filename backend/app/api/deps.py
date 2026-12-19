from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Header
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.errors import AuthenticationError
from app.core.security import decode_access_token
from app.models import User


def current_user(
    db: Annotated[Session, Depends(get_db)],
    authorization: Annotated[str | None, Header()] = None,
) -> User:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise AuthenticationError("Sign in required.")
    token = authorization.split(" ", 1)[1].strip()
    payload = decode_access_token(token, get_settings())
    try:
        user_id = int(payload["sub"])
    except (TypeError, ValueError) as exc:
        raise AuthenticationError("Invalid authentication token.") from exc
    user = db.get(User, user_id)
    if user is None:
        raise AuthenticationError("Sign in required.")
    return user
