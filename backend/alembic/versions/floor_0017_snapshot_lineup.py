"""the check-in snapshot keeps each fielded member's figures

Revision ID: floor_0017
Revises: floor_0016

A team discipline's draw seeds its members by their own ratings, so the
snapshot keeps each one's facts, not the key alone (design draw-teams-apart
D5). Snapshots taken before have an empty lineup and read as they did.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "floor_0017"
down_revision: str | Sequence[str] | None = "floor_0016"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("floor_snapshot_entrants") as batch:
        batch.add_column(sa.Column("lineup", sa.JSON(), nullable=False, server_default="[]"))


def downgrade() -> None:
    with op.batch_alter_table("floor_snapshot_entrants") as batch:
        batch.drop_column("lineup")
