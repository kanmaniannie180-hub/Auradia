"""Recommendations, memory ledger and weekly reflection."""

from collections import Counter
from datetime import UTC, datetime, timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import current_user, has_consent
from app.api.insights import compute, records_for, zone
from app.core import crypto
from app.db.models import Entry, Memory, Recommendation, Resource, Signal, User, new_id
from app.db.session import get_session
from app.llm import gateway
from app.memory import reflection
from app.recommend import score
from app.safety import gate

router = APIRouter(tags=["guide"])


def require(session: Session, user: User, purpose: str) -> None:
    if not has_consent(session, user.id, purpose):
        raise HTTPException(403, f"Turn on {purpose.replace('_', ' ')} in Settings first")


# --- recommendations ---------------------------------------------------------

def interests(session: Session, user_id: str) -> Counter:
    rows = session.execute(
        select(Entry.activities, Signal.emotions)
        .outerjoin(Signal, Signal.entry_id == Entry.id)
        .where(Entry.user_id == user_id, Entry.created_at >= datetime.now(UTC) - timedelta(14))
    ).all()
    found: Counter = Counter()
    for activities, emotions in rows:
        found.update(activities)
        found.update(e for e in emotions or [] if e != "neutral")
    return found


def top_resources(session: Session, user_id: str) -> list[tuple[Resource, str]]:
    resources = {r.id: r for r in session.scalars(select(Resource))}
    past = {
        r.resource_id: r
        for r in session.scalars(select(Recommendation).where(Recommendation.user_id == user_id))
    }
    now = datetime.now(UTC)
    history = {
        key: score.History(
            r.helpful, r.dismissed, timedelta(hours=12) < now - r.shown_at < timedelta(days=3)
        )
        for key, r in past.items()
    }
    rated = [
        (frozenset(resources[k].tags), r.helpful)
        for k, r in past.items()
        if r.helpful is not None and k in resources
    ]
    items = [score.Candidate(r.id, frozenset(r.tags)) for r in resources.values()]
    ranked = score.rank(items, interests(session, user_id), history, rated)
    return [(resources[item.id], reason) for item, _, reason in ranked[:3]]


class Feedback(BaseModel):
    action: Literal["helpful", "not_helpful", "dismiss"]


@router.get("/recommendations")
def recommendations(
    user: User = Depends(current_user), session: Session = Depends(get_session)
) -> list[dict]:
    require(session, user, "analysis")
    out = []
    for resource, reason in top_resources(session, user.id):
        row = session.get(Recommendation, (user.id, resource.id))
        if row is None:
            session.add(Recommendation(user_id=user.id, resource_id=resource.id, reason=reason))
        elif datetime.now(UTC) - row.shown_at > timedelta(days=3):
            row.shown_at = datetime.now(UTC)
        out.append({"id": resource.id, "title": resource.title, "url": resource.url,
                    "summary": resource.summary, "reason": reason,
                    "helpful": row.helpful if row else None})
    session.commit()
    return out


@router.post("/recommendations/{resource_id}/feedback", status_code=204)
def feedback(
    resource_id: str,
    body: Feedback,
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
) -> Response:
    row = session.get(Recommendation, (user.id, resource_id))
    if row is None:
        raise HTTPException(404, "That resource has not been shown to you")
    if body.action == "dismiss":
        row.dismissed = True
    else:
        row.helpful = body.action == "helpful"
    session.commit()
    return Response(status_code=204)


# --- memory ledger -----------------------------------------------------------

class MemoryIn(BaseModel):
    value: str = Field(min_length=1, max_length=300)


class Approve(BaseModel):
    key: str


def memory_out(memory: Memory, user: User) -> dict:
    return {
        "id": memory.id,
        "kind": memory.kind,
        "value": crypto.decrypt(
            memory.ciphertext, memory.nonce, user.wrapped_data_key, user.id, memory.id
        ),
        "source_entry_ids": memory.source_entry_ids,
        "created_at": memory.created_at,
    }


def my_memories(session: Session, user: User) -> list[dict]:
    rows = session.scalars(
        select(Memory).where(Memory.user_id == user.id).order_by(Memory.created_at)
    )
    return [memory_out(m, user) for m in rows]


def store(session: Session, user: User, kind: str, value: str, sources: list[str]) -> dict:
    memory_id = new_id()
    ciphertext, nonce = crypto.encrypt(value, user.wrapped_data_key, user.id, memory_id)
    memory = Memory(id=memory_id, user_id=user.id, kind=kind, ciphertext=ciphertext,
                    nonce=nonce, source_entry_ids=sources)
    session.add(memory)
    session.commit()
    return memory_out(memory, user)


def proposals(session: Session, user: User, tz: str) -> list[dict]:
    """Suggestions are computed, and nothing is stored until the user approves one."""
    saved = {m["value"] for m in my_memories(session, user)}
    return [
        {"key": i.key, "value": i.text, "source_entry_ids": i.evidence_entry_ids}
        for i in compute(session, user, tz)
        if i.type != "trend" and i.text not in saved
    ]


@router.get("/memories")
def list_memories(
    user: User = Depends(current_user), session: Session = Depends(get_session)
) -> list[dict]:
    return my_memories(session, user)


@router.get("/memories/proposals")
def list_proposals(
    tz: str = "Asia/Kolkata",
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
) -> list[dict]:
    require(session, user, "memory")
    return proposals(session, user, tz)


@router.post("/memories/proposals", status_code=201)
def approve(
    body: Approve,
    tz: str = "Asia/Kolkata",
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
) -> dict:
    require(session, user, "memory")
    found = next((p for p in proposals(session, user, tz) if p["key"] == body.key), None)
    if found is None:
        raise HTTPException(404, "That suggestion no longer applies")
    return store(session, user, "pattern", found["value"], found["source_entry_ids"])


@router.post("/memories", status_code=201)
def add_memory(
    body: MemoryIn,
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
) -> dict:
    require(session, user, "memory")
    if gate.is_risk(body.value):
        raise HTTPException(422, "Not saved. If you are struggling, open the Help page now.")
    return store(session, user, "note", body.value, [])


def owned(session: Session, user: User, memory_id: str) -> Memory:
    memory = session.scalar(
        select(Memory).where(Memory.id == memory_id, Memory.user_id == user.id)
    )
    if memory is None:
        raise HTTPException(404, "Memory not found")
    return memory


@router.patch("/memories/{memory_id}")
def edit_memory(
    memory_id: str,
    body: MemoryIn,
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
) -> dict:
    require(session, user, "memory")
    memory = owned(session, user, memory_id)
    if gate.is_risk(body.value):
        raise HTTPException(422, "Not saved. If you are struggling, open the Help page now.")
    memory.ciphertext, memory.nonce = crypto.encrypt(
        body.value, user.wrapped_data_key, user.id, memory.id
    )
    session.commit()
    return memory_out(memory, user)


@router.delete("/memories/{memory_id}", status_code=204)
def delete_memory(
    memory_id: str,
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
) -> Response:
    session.delete(owned(session, user, memory_id))
    session.commit()
    return Response(status_code=204)


# --- weekly reflection -------------------------------------------------------

@router.post("/reflections")
def reflect(
    tz: str = "Asia/Kolkata",
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
) -> dict:
    require(session, user, "analysis")
    zone_info = zone(tz)
    stats = reflection.collect_stats(
        records_for(session, user.id), datetime.now(zone_info).date(), zone_info
    )
    picked = reflection.pick_themes(stats)
    if not picked:
        return {"status": "insufficient_data"}
    memories = (
        [m["value"] for m in my_memories(session, user)]
        if has_consent(session, user.id, "memory") else []
    )
    resources = [
        {"id": r.id, "title": r.title, "url": r.url}
        for r, _ in top_resources(session, user.id)
    ]
    facts = reflection.build_facts(
        picked, memories, [{"id": r["id"], "title": r["title"]} for r in resources]
    )
    draft, source = gateway.reflect(
        facts,
        has_consent(session, user.id, "external_llm"),
        reflection.template(picked, resources),
    )
    return {
        "status": "ok",
        "source": source,
        "summary": draft.summary,
        "questions": draft.questions,
        "resources": [r for r in resources if r["id"] in draft.resource_ids],
        "evidence_entry_ids": sorted({i for p in picked for i in p.evidence_entry_ids}),
    }
