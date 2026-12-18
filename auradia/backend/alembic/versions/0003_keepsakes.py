"""gratitude notes, time capsules, feelings on entries"""

import sqlalchemy as sa

from alembic import op

revision = "0003"
down_revision = "0002"


def upgrade() -> None:
    op.add_column("entries", sa.Column("feeling", sa.String(10), nullable=True))
    op.add_column("entries", sa.Column("intensity", sa.SmallInteger, nullable=True))
    op.create_table(
        "keepsakes",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"),
                  nullable=False),
        sa.Column("kind", sa.String(10), nullable=False),
        sa.Column("ciphertext", sa.LargeBinary, nullable=False),
        sa.Column("nonce", sa.LargeBinary, nullable=False),
        sa.Column("opens_on", sa.Date, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_keepsakes_user_id", "keepsakes", ["user_id"])


def downgrade() -> None:
    op.drop_table("keepsakes")
    op.drop_column("entries", "intensity")
    op.drop_column("entries", "feeling")
