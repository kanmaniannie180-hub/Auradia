from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.api.deps import current_user
from app.api.entries import to_out
from app.api.guide import my_memories
from app.api.keepsakes import to_out as keepsake_out
from app.db.models import Consent, Entry, Keepsake, Memory, Recommendation, Signal, User
from app.db.session import get_session

router = APIRouter(tags=["account"])


class Consents(BaseModel):
    analysis: bool = False
    memory: bool = False
    external_llm: bool = False


def read_consents(session: Session, user_id: str) -> Consents:
    rows = session.scalars(select(Consent).where(Consent.user_id == user_id))
    return Consents(**{r.purpose: r.granted for r in rows})


@router.get("/consents")
def get_consents(
    user: User = Depends(current_user), session: Session = Depends(get_session)
) -> Consents:
    return read_consents(session, user.id)


@router.put("/consents")
def put_consents(
    body: Consents,
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
) -> Consents:
    for purpose, granted in body.model_dump().items():
        session.merge(Consent(user_id=user.id, purpose=purpose, granted=granted))
    if not body.analysis:
        # Withdrawing consent also removes what analysis had derived.
        mine = select(Entry.id).where(Entry.user_id == user.id)
        session.execute(delete(Signal).where(Signal.entry_id.in_(mine)))
        session.execute(
            delete(Keepsake).where(Keepsake.user_id == user.id, Keepsake.kind == "nudge")
        )
    if not body.memory:
        session.execute(delete(Memory).where(Memory.user_id == user.id))
    session.commit()
    return read_consents(session, user.id)


@router.get("/me/export")
def export(
    user: User = Depends(current_user), session: Session = Depends(get_session)
) -> dict:
    rows = session.execute(
        select(Entry, Signal)
        .outerjoin(Signal, Signal.entry_id == Entry.id)
        .where(Entry.user_id == user.id)
        .order_by(Entry.created_at)
    ).all()
    return {
        "email": user.email,
        "created_at": user.created_at,
        "consents": read_consents(session, user.id),
        "entries": [to_out(e, user, s) for e, s in rows],
        "memories": my_memories(session, user),
        "keepsakes": [
            keepsake_out(k, user, None)
            for k in session.scalars(select(Keepsake).where(Keepsake.user_id == user.id))
        ],
        "recommendation_feedback": [
            {"resource_id": r.resource_id, "helpful": r.helpful, "dismissed": r.dismissed}
            for r in session.scalars(
                select(Recommendation).where(Recommendation.user_id == user.id)
            )
        ],
    }


@router.delete("/me", status_code=204)
def delete_account(
    user: User = Depends(current_user), session: Session = Depends(get_session)
) -> Response:
    # Cascades to consents, entries and signals. The wrapped data key goes with the row.
    session.execute(delete(User).where(User.id == user.id))
    session.commit()
    return Response(status_code=204)
