"""where an entry came from (typed or spoken)"""

import sqlalchemy as sa

from alembic import op

revision = "0004"
down_revision = "0003"


def upgrade() -> None:
    op.add_column("entries", sa.Column("source", sa.String(10), nullable=True))


def downgrade() -> None:
    op.drop_column("entries", "source")
