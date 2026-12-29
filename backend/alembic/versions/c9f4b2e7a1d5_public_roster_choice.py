"""whether a side event's attendees are listed publicly

Revision ID: c9f4b2e7a1d5
Revises: b7e3a9c5d1f2
Create Date: 2026-12-29 12:00:00.000000

Adds `extra_items.public_roster` (spec public-entrants, The organizer chooses
which side events are listed). Every existing item is listed, as it was before
there was a choice.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c9f4b2e7a1d5"
down_revision: str | Sequence[str] | None = "b7e3a9c5d1f2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("extra_items") as batch_op:
        batch_op.add_column(
            sa.Column("public_roster", sa.Boolean(), nullable=False, server_default=sa.true())
        )
    with op.batch_alter_table("extra_items") as batch_op:
        batch_op.alter_column("public_roster", server_default=None)


def downgrade() -> None:
    with op.batch_alter_table("extra_items") as batch_op:
        batch_op.drop_column("public_roster")
