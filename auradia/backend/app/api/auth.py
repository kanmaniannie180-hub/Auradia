from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core import crypto, security
from app.db.models import Consent, User, new_id
from app.db.session import get_session

router = APIRouter(prefix="/auth", tags=["auth"])
PURPOSES = ("analysis", "memory", "external_llm")


class Credentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class Register(Credentials):
    is_adult: bool


class Token(BaseModel):
    access_token: str


@router.post("/register", status_code=201)
def register(body: Register, session: Session = Depends(get_session)) -> Token:
    if not body.is_adult:
        raise HTTPException(422, "Auradia is only for people aged 18 or over")
    user_id = new_id()
    session.add(
        User(
            id=user_id,
            email=body.email.lower(),
            password_hash=security.hash_password(body.password),
            wrapped_data_key=crypto.new_wrapped_key(user_id),
        )
    )
    try:
        session.flush()
    except IntegrityError as exc:
        raise HTTPException(409, "That email is already registered") from exc
    session.add_all(Consent(user_id=user_id, purpose=p, granted=False) for p in PURPOSES)
    session.commit()
    return Token(access_token=security.create_token(user_id))


@router.post("/login")
def login(body: Credentials, session: Session = Depends(get_session)) -> Token:
    user = session.scalar(select(User).where(User.email == body.email.lower()))
    stored = user.password_hash if user else security.DUMMY_HASH
    if not security.verify_password(stored, body.password) or user is None:
        raise HTTPException(401, "Wrong email or password")
    return Token(access_token=security.create_token(user.id))
