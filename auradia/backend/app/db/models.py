import uuid
from datetime import UTC, date, datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import ARRAY, JSON, Date, DateTime, ForeignKey, LargeBinary, SmallInteger, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def new_id() -> str:
    return str(uuid.uuid4())


def now() -> datetime:
    return datetime.now(UTC)


class Base(DeclarativeBase):
    pass


def owner(**kw) -> Mapped[str]:
    return mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, **kw)


class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(200))
    wrapped_data_key: Mapped[bytes] = mapped_column(LargeBinary)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Consent(Base):
    __tablename__ = "consents"
    user_id: Mapped[str] = owner(primary_key=True)
    purpose: Mapped[str] = mapped_column(String(20), primary_key=True)
    granted: Mapped[bool] = mapped_column(default=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)


class Entry(Base):
    __tablename__ = "entries"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = owner()
    ciphertext: Mapped[bytes] = mapped_column(LargeBinary)
    nonce: Mapped[bytes] = mapped_column(LargeBinary)
    mood: Mapped[int] = mapped_column(SmallInteger)
    activities: Mapped[list[str]] = mapped_column(ARRAY(String(30)), default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, index=True)
    feeling: Mapped[str | None] = mapped_column(String(10), nullable=True)
    intensity: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    source: Mapped[str | None] = mapped_column(String(10), nullable=True)


class Signal(Base):
    __tablename__ = "signals"
    entry_id: Mapped[str] = mapped_column(
        ForeignKey("entries.id", ondelete="CASCADE"), primary_key=True
    )
    emotion_scores: Mapped[dict] = mapped_column(JSON)
    emotions: Mapped[list[str]] = mapped_column(ARRAY(String(30)))
    topics: Mapped[list[str]] = mapped_column(ARRAY(String(30)), default=list)
    embedding: Mapped[list[float] | None] = mapped_column(Vector(384), nullable=True)
    model_version: Mapped[str] = mapped_column(String(60))


class Resource(Base):
    __tablename__ = "resources"
    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    url: Mapped[str] = mapped_column(String(300), unique=True)
    title: Mapped[str] = mapped_column(String(120))
    summary: Mapped[str] = mapped_column(String(500))
    tags: Mapped[list[str]] = mapped_column(ARRAY(String(30)))
    embedding: Mapped[list[float] | None] = mapped_column(Vector(), nullable=True)


class Recommendation(Base):
    __tablename__ = "recommendations"
    user_id: Mapped[str] = owner(primary_key=True)
    resource_id: Mapped[str] = mapped_column(
        ForeignKey("resources.id", ondelete="CASCADE"), primary_key=True
    )
    reason: Mapped[str] = mapped_column(String(200))
    shown_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    helpful: Mapped[bool | None] = mapped_column(nullable=True)
    dismissed: Mapped[bool] = mapped_column(default=False)


class Memory(Base):
    __tablename__ = "memories"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = owner()
    kind: Mapped[str] = mapped_column(String(20))
    ciphertext: Mapped[bytes] = mapped_column(LargeBinary)
    nonce: Mapped[bytes] = mapped_column(LargeBinary)
    source_entry_ids: Mapped[list[str]] = mapped_column(ARRAY(String(36)), default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Keepsake(Base):
    """Gratitude notes and time capsules. Text is encrypted like journal entries."""

    __tablename__ = "keepsakes"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = owner()
    kind: Mapped[str] = mapped_column(String(10))
    ciphertext: Mapped[bytes] = mapped_column(LargeBinary)
    nonce: Mapped[bytes] = mapped_column(LargeBinary)
    opens_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
