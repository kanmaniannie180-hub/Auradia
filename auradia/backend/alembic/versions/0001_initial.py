"""users, consents, entries, signals"""

import sqlalchemy as sa
from pgvector.sqlalchemy import Vector

from alembic import op

revision = "0001"
down_revision = None


def _owner(primary: bool = False) -> sa.Column:
    return sa.Column(
        "user_id",
        sa.String(36),
        sa.ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=primary,
        nullable=False,
    )


def _time(name: str) -> sa.Column:
    return sa.Column(name, sa.DateTime(timezone=True), nullable=False)


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.create_table(
        "users",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("email", sa.String(254), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(200), nullable=False),
        sa.Column("wrapped_data_key", sa.LargeBinary, nullable=False),
        _time("created_at"),
    )
    op.create_table(
        "consents",
        _owner(primary=True),
        sa.Column("purpose", sa.String(20), primary_key=True),
        sa.Column("granted", sa.Boolean, nullable=False),
        _time("updated_at"),
    )
    op.create_index("ix_consents_user_id", "consents", ["user_id"])
    op.create_table(
        "entries",
        sa.Column("id", sa.String(36), primary_key=True),
        _owner(),
        sa.Column("ciphertext", sa.LargeBinary, nullable=False),
        sa.Column("nonce", sa.LargeBinary, nullable=False),
        sa.Column("mood", sa.SmallInteger, nullable=False),
        sa.Column("activities", sa.ARRAY(sa.String(30)), nullable=False),
        _time("created_at"),
    )
    op.create_index("ix_entries_user_id", "entries", ["user_id"])
    op.create_index("ix_entries_created_at", "entries", ["created_at"])
    op.create_table(
        "signals",
        sa.Column(
            "entry_id",
            sa.String(36),
            sa.ForeignKey("entries.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("emotion_scores", sa.JSON, nullable=False),
        sa.Column("emotions", sa.ARRAY(sa.String(30)), nullable=False),
        sa.Column("topics", sa.ARRAY(sa.String(30)), nullable=False),
        sa.Column("embedding", Vector(384), nullable=True),
        sa.Column("model_version", sa.String(60), nullable=False),
    )


def downgrade() -> None:
    for table in ("signals", "entries", "consents", "users"):
        op.drop_table(table)
