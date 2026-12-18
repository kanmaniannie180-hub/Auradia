from dataclasses import asdict
from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import current_user, has_consent
from app.api.entries import EntryOut, to_out
from app.db.models import Entry, Signal, User
from app.db.session import get_session
from app.patterns import engine

router = APIRouter(prefix="/insights", tags=["insights"])


def compute(session: Session, user: User, tz_name: str) -> list[engine.Insight]:
    """Computed on each read, so a deleted entry can never linger in an insight."""
    if not has_consent(session, user.id, "analysis"):
        raise HTTPException(403, "Turn on analysis in Settings to see insights")
    tz = zone(tz_name)
    return engine.all_insights(records_for(session, user.id), datetime.now(tz).date(), tz)


def zone(tz_name: str) -> ZoneInfo:
    try:
        return ZoneInfo(tz_name)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise HTTPException(422, "Unknown timezone") from exc


def records_for(session: Session, user_id: str) -> list[engine.Record]:
    rows = session.execute(
        select(Entry.id, Entry.created_at, Entry.mood, Entry.activities, Signal.topics,
               Entry.feeling)
        .outerjoin(Signal, Signal.entry_id == Entry.id)
        .where(Entry.user_id == user_id)
    ).all()
    # The user's own tags plus topics found in the text, without double counting.
    return [
        engine.Record(i, c, m, tuple(sorted({*a, *(t or [])})), f) for i, c, m, a, t, f in rows
    ]


@router.get("")
def list_insights(
    tz: str = "Asia/Kolkata",
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
) -> dict:
    found = compute(session, user, tz)
    return {
        "status": "ok" if found else "insufficient_data",
        "insights": [asdict(i) for i in found],
    }


@router.get("/{key}/evidence")
def evidence(
    key: str,
    tz: str = "Asia/Kolkata",
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
) -> list[EntryOut]:
    insight = next((i for i in compute(session, user, tz) if i.key == key), None)
    if insight is None:
        raise HTTPException(404, "Insight not found")
    rows = session.execute(
        select(Entry, Signal)
        .outerjoin(Signal, Signal.entry_id == Entry.id)
        .where(Entry.user_id == user.id, Entry.id.in_(insight.evidence_entry_ids))
        .order_by(Entry.created_at.desc())
    ).all()
    return [to_out(e, user, s) for e, s in rows]
