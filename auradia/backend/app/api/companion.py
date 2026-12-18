"""Ripple Effects, the guided Coach and gentle nudges."""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api import keepsakes
from app.api.deps import current_user, has_consent
from app.api.insights import zone
from app.companion import engine
from app.db.models import Entry, Keepsake, User
from app.db.session import get_session
from app.safety import gate

router = APIRouter(tags=["companion"])


class RippleIn(BaseModel):
    text: str = Field(min_length=3, max_length=600)


class CoachIn(BaseModel):
    text: str = Field(min_length=1, max_length=600)
    turn: int = Field(default=0, ge=0)


def crisis() -> dict:
    return {"crisis": True, "resources": gate.RESOURCES}


@router.post("/ripples")
def make_ripple(
    body: RippleIn,
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
) -> dict:
    # Safety first: matched text gets help, never a pros-and-cons answer.
    if gate.is_risk(body.text):
        return crisis()
    result = engine.ripple(body.text)
    keepsakes.save(session, user, "ripple", {"text": body.text, **result})
    session.commit()
    return {"crisis": False, **result}


@router.post("/coach")
def coach(body: CoachIn, user: User = Depends(current_user)) -> dict:
    """Nothing typed here is stored."""
    if gate.is_risk(body.text):
        return crisis()
    return {"crisis": False, **engine.coach(body.text, body.turn)}


@router.post("/nudges", status_code=201)
def make_nudge(
    tz: str = "Asia/Kolkata",
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
) -> dict:
    if not has_consent(session, user.id, "analysis"):
        raise HTTPException(403, "Turn on analysis in Settings to get nudges")
    feelings = session.scalars(
        select(Entry.feeling)
        .where(Entry.user_id == user.id, Entry.feeling.is_not(None))
        .order_by(Entry.created_at.desc())
        .limit(5)
    ).all()
    seen = len(session.scalars(
        select(Keepsake.id).where(Keepsake.user_id == user.id, Keepsake.kind == "nudge")
    ).all())
    result = engine.nudge(list(feelings), datetime.now(zone(tz)).hour, seen)
    keepsakes.save(session, user, "nudge", result)
    session.commit()
    return result
