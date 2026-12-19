from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import AuthenticationError, ConflictError, PermissionDenied, ValidationFailed
from app.core.security import hash_password, verify_password
from app.models import User


def register_user(db: Session, *, name: str, email: str, password: str, settings: Settings) -> User:
    if not settings.allow_registration:
        raise PermissionDenied("Registration is closed.")
    cleaned_name = " ".join(name.split())
    cleaned_email = email.strip().lower()
    if len(cleaned_name) < 1 or len(cleaned_name) > 80:
        raise ValidationFailed("Name should be 1–80 characters.")
    if len(password) < 8:
        raise ValidationFailed("Use at least 8 characters for the password.")
    if len(password.encode()) > 72:
        raise ValidationFailed("Password is too long.")
    existing = db.scalar(select(User).where(User.email == cleaned_email))
    if existing is not None:
        raise ConflictError("An account with that email already exists.")
    user = User(email=cleaned_email, name=cleaned_name, password_hash=hash_password(password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate(db: Session, *, email: str, password: str) -> User:
    user = db.scalar(select(User).where(User.email == email.strip().lower()))
    if user is None or not verify_password(password, user.password_hash):
        raise AuthenticationError("Email or password is wrong.")
    return user
