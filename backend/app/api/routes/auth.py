from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import current_user
from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import create_access_token
from app.models import User
from app.schemas.io import LoginIn, RegisterIn, TokenOut, UserOut
from app.services.auth import authenticate, register_user

router = APIRouter(prefix="/auth", tags=["auth"])


def _token(user: User) -> TokenOut:
    return TokenOut(token=create_access_token(user.id, get_settings()), user=UserOut.model_validate(user))


@router.post("/register", response_model=TokenOut, status_code=201)
def register(payload: RegisterIn, db: Session = Depends(get_db)) -> TokenOut:
    user = register_user(
        db,
        name=payload.name,
        email=payload.email,
        password=payload.password,
        settings=get_settings(),
    )
    return _token(user)


@router.post("/login", response_model=TokenOut)
def login(payload: LoginIn, db: Session = Depends(get_db)) -> TokenOut:
    user = authenticate(db, email=payload.email, password=payload.password)
    return _token(user)


@router.get("/me", response_model=UserOut)
def me(user: Annotated[User, Depends(current_user)]) -> User:
    return user
