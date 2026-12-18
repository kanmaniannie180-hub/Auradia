import logging
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field, field_validator, model_validator
from sqlalchemy import any_, literal, select
from sqlalchemy import delete as delete_rows
from sqlalchemy.orm import Session

from app.api.deps import current_user, has_consent
from app.core import crypto
from app.db.models import Entry, Memory, Signal, User, new_id
from app.db.session import get_session
from app.nlp import queue
from app.safety import gate

router = APIRouter(prefix="/entries", tags=["entries"])
log = logging.getLogger("auradia")

ACTIVITIES = {
    "work", "study", "sleep", "family", "friends", "health", "money", "exercise", "hobbies",
}


# The mood score used in trends when a feeling is picked.
FEELINGS = {
    "happy": 5, "excited": 5, "grateful": 5, "calm": 4, "neutral": 3,
    "tired": 2, "anxious": 2, "stressed": 2, "sad": 1, "angry": 1,
}


class EntryIn(BaseModel):
    text: str = Field(default="", max_length=5000)
    mood: int | None = Field(default=None, ge=1, le=5)
    feeling: str | None = None
    intensity: int | None = Field(default=None, ge=1, le=5)
    activities: list[str] = Field(default_factory=list, max_length=len(ACTIVITIES))
    source: Literal["voice"] | None = None

    @field_validator("activities")
    @classmethod
    def known(cls, value: list[str]) -> list[str]:
        if not set(value) <= ACTIVITIES:
            raise ValueError("unknown activity")
        return sorted(set(value))

    @model_validator(mode="after")
    def complete(self):
        if self.feeling is not None:
            if self.feeling not in FEELINGS:
                raise ValueError("unknown feeling")
            self.mood = FEELINGS[self.feeling]
        elif self.mood is None or not self.text.strip():
            raise ValueError("pick a feeling, or give a mood and some text")
        return self


class EntryOut(BaseModel):
    id: str
    text: str
    mood: int
    activities: list[str]
    emotions: list[str]
    feeling: str | None = None
    intensity: int | None = None
    source: str | None = None
    created_at: datetime


class Saved(BaseModel):
    entry: EntryOut
    crisis: bool
    resources: list[dict]


def to_out(entry: Entry, user: User, signal: Signal | None) -> EntryOut:
    text = crypto.decrypt(
        entry.ciphertext, entry.nonce, user.wrapped_data_key, user.id, entry.id
    )
    return EntryOut(
        id=entry.id,
        text=text,
        mood=entry.mood,
        activities=entry.activities,
        emotions=signal.emotions if signal else [],
        feeling=entry.feeling,
        intensity=entry.intensity,
        source=entry.source,
        created_at=entry.created_at,
    )


@router.post("", status_code=201)
def create(
    body: EntryIn,
    background: BackgroundTasks,
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
) -> Saved:
    # Safety first: nothing below may run a model on text that matched.
    crisis = gate.is_risk(body.text)

    entry_id = new_id()
    ciphertext, nonce = crypto.encrypt(body.text, user.wrapped_data_key, user.id, entry_id)
    entry = Entry(
        id=entry_id,
        user_id=user.id,
        ciphertext=ciphertext,
        nonce=nonce,
        mood=body.mood,
        feeling=body.feeling,
        intensity=body.intensity,
        source=body.source,
        activities=body.activities,
    )
    session.add(entry)
    session.commit()

    if not crisis and has_consent(session, user.id, "analysis"):
        background.add_task(queue.enqueue_classify, entry_id)

    return Saved(
        entry=to_out(entry, user, None),
        crisis=crisis,
        resources=gate.RESOURCES if crisis else [],
    )


@router.get("")
def list_entries(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
) -> list[EntryOut]:
    rows = session.execute(
        select(Entry, Signal)
        .outerjoin(Signal, Signal.entry_id == Entry.id)
        .where(Entry.user_id == user.id)
        .order_by(Entry.created_at.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return [to_out(entry, user, signal) for entry, signal in rows]


@router.delete("/{entry_id}", status_code=204)
def delete(
    entry_id: str,
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
) -> Response:
    entry = session.scalar(select(Entry).where(Entry.id == entry_id, Entry.user_id == user.id))
    if entry is None:
        raise HTTPException(404, "Entry not found")
    session.delete(entry)
    # A memory built from this entry goes with it.
    session.execute(
        delete_rows(Memory).where(
            Memory.user_id == user.id, literal(entry_id) == any_(Memory.source_entry_ids)
        )
    )
    session.commit()
    return Response(status_code=204)
