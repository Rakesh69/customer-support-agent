from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.present import help_out
from app.core.config import get_settings
from app.core.database import get_db
from app.schemas.io import HelpIn, HelpOut
from app.services.desk import customer_turn, load_by_token, request_person
from app.services.rate import hit

router = APIRouter(prefix="/help", tags=["help"])


def _client(request: Request) -> str:
    if request.client is None:
        return "unknown"
    return request.client.host


@router.post("/messages", response_model=HelpOut)
def post_message(payload: HelpIn, request: Request, db: Session = Depends(get_db)) -> HelpOut:
    hit(_client(request), get_settings().help_rate_limit)
    conversation = customer_turn(
        db,
        token=payload.token,
        name=payload.name,
        email=str(payload.email) if payload.email else None,
        message=payload.message,
        settings=get_settings(),
    )
    return help_out(conversation)


@router.get("/{token}", response_model=HelpOut)
def read_thread(token: str, db: Session = Depends(get_db)) -> HelpOut:
    return help_out(load_by_token(db, token))


@router.post("/{token}/handoff", response_model=HelpOut)
def handoff(token: str, request: Request, db: Session = Depends(get_db)) -> HelpOut:
    hit(_client(request), get_settings().help_rate_limit)
    return help_out(request_person(db, token))
