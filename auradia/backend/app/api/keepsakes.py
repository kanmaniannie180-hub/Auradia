"""Things a user keeps: gratitude notes, time capsules, ripples and nudges.

Each row is one encrypted JSON document, private to its owner.
"""

import json
from datetime import UTC, date, datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import current_user
from app.api.entries import FEELINGS
from app.api.insights import zone
from app.core import crypto
from app.db.models import Keepsake, User, new_id
from app.db.session import get_session
from app.safety import gate

router = APIRouter(prefix="/keepsakes", tags=["keepsakes"])
Kind = Literal["gratitude", "capsule", "ripple", "nudge"]
SEALED = ("text", "image", "audio", "reflection")
MEDIA_MAX = 1_400_000


class KeepsakeIn(BaseModel):
    kind: Literal["gratitude", "capsule"]
    text: str = Field(min_length=1, max_length=1000)
    opens_on: date | None = None
    title: str = Field(default="", max_length=80)
    feeling: str | None = None
    tags: list[str] = Field(default_factory=list, max_length=8)
    image: str | None = Field(
        default=None, max_length=MEDIA_MAX, pattern=r"^data:image/jpeg;base64,[A-Za-z0-9+/=]+$"
    )
    audio: str | None = Field(
        default=None, max_length=MEDIA_MAX,
        pattern=r"^data:audio/(webm|mp4|ogg)(;codecs=[\w.]+)?;base64,[A-Za-z0-9+/=]+$",
    )

    @model_validator(mode="after")
    def check(self):
        if (self.kind == "capsule") != (self.opens_on is not None):
            raise ValueError("only a time capsule has an opening date, and it needs one")
        if self.feeling is not None and self.feeling not in FEELINGS:
            raise ValueError("unknown feeling")
        if any(len(tag) > 20 for tag in self.tags):
            raise ValueError("tag too long")
        return self


class OpenIn(BaseModel):
    reflection: str = Field(default="", max_length=1000)


def save(
    session: Session, user: User, kind: str, doc: dict,
    opens_on: date | None = None, created_at: datetime | None = None,
) -> str:
    item_id = new_id()
    ciphertext, nonce = crypto.encrypt(json.dumps(doc), user.wrapped_data_key, user.id, item_id)
    session.add(Keepsake(
        id=item_id, user_id=user.id, kind=kind, ciphertext=ciphertext, nonce=nonce,
        opens_on=opens_on, created_at=created_at or datetime.now(UTC),
    ))
    return item_id


def read(item: Keepsake, user: User) -> dict:
    raw = crypto.decrypt(item.ciphertext, item.nonce, user.wrapped_data_key, user.id, item.id)
    # Rows written before documents were introduced hold the bare text.
    return json.loads(raw) if raw.startswith('{"') else {"text": raw}


def to_out(item: Keepsake, user: User, today: date | None) -> dict:
    """`today` is None for exports, which include everything the user owns."""
    locked = bool(today and item.opens_on and item.opens_on > today)
    doc = read(item, user)
    if locked:
        doc = {k: v for k, v in doc.items() if k not in SEALED}
    return {"text": None, **doc, "id": item.id, "kind": item.kind, "locked": locked,
            "opens_on": item.opens_on, "created_at": item.created_at}


def owned(session: Session, user: User, item_id: str) -> Keepsake:
    item = session.scalar(
        select(Keepsake).where(Keepsake.id == item_id, Keepsake.user_id == user.id)
    )
    if item is None:
        raise HTTPException(404, "Not found")
    return item


@router.get("")
def list_keepsakes(
    kind: Kind,
    tz: str = "Asia/Kolkata",
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
) -> list[dict]:
    today = datetime.now(zone(tz)).date()
    rows = session.scalars(
        select(Keepsake)
        .where(Keepsake.user_id == user.id, Keepsake.kind == kind)
        .order_by(Keepsake.created_at.desc())
        .limit(100)
    )
    return [to_out(item, user, today) for item in rows]


@router.post("", status_code=201)
def create(
    body: KeepsakeIn,
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
) -> dict:
    crisis = gate.is_risk(f"{body.title}\n{body.text}")
    doc = body.model_dump(exclude={"kind", "opens_on"}, exclude_defaults=True)
    item_id = save(session, user, body.kind, doc, body.opens_on)
    session.commit()
    return {"id": item_id, "crisis": crisis, "resources": gate.RESOURCES if crisis else []}


@router.post("/{item_id}/open")
def open_capsule(
    item_id: str,
    body: OpenIn,
    tz: str = "Asia/Kolkata",
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
) -> dict:
    item = owned(session, user, item_id)
    today = datetime.now(zone(tz)).date()
    if item.kind != "capsule" or item.opens_on > today:
        raise HTTPException(409, "This capsule is not ready to open")
    doc = read(item, user)
    doc.setdefault("opened_at", datetime.now(UTC).isoformat())
    if body.reflection:
        doc["reflection"] = body.reflection
    item.ciphertext, item.nonce = crypto.encrypt(
        json.dumps(doc), user.wrapped_data_key, user.id, item.id
    )
    session.commit()
    crisis = gate.is_risk(body.reflection)
    return {"item": to_out(item, user, today), "crisis": crisis,
            "resources": gate.RESOURCES if crisis else []}


@router.delete("/{item_id}", status_code=204)
def delete(
    item_id: str,
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
) -> Response:
    session.delete(owned(session, user, item_id))
    session.commit()
    return Response(status_code=204)
