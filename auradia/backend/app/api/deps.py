from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import read_token
from app.db.models import Consent, User
from app.db.session import get_session

bearer = HTTPBearer(auto_error=False)


def current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    session: Session = Depends(get_session),
) -> User:
    user_id = read_token(creds.credentials) if creds else None
    # Looking the user up means a token stops working once the account is deleted.
    user = session.get(User, user_id) if user_id else None
    if user is None:
        raise HTTPException(401, "Not signed in")
    return user


def has_consent(session: Session, user_id: str, purpose: str) -> bool:
    row = session.get(Consent, (user_id, purpose))
    return bool(row and row.granted)
