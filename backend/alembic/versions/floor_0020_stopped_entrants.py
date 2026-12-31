"""who does not continue is marked

Revision ID: floor_0020
Revises: floor_0019

"Nepokračuje" is a row of its own, not a result (design split-pool-results
D4). Rankings already frozen keep their places.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "floor_0020"
down_revision: str | Sequence[str] | None = "floor_0019"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "floor_stopped_entrants",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("tournament_id", sa.Integer(), nullable=False),
        sa.Column("discipline_id", sa.Integer(), nullable=False),
        sa.Column("entrant_key", sa.String(length=80), nullable=False),
        sa.Column("marked_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("marked_by", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(
            ["discipline_id"],
            ["disciplines.id"],
            name=op.f("fk_floor_stopped_entrants_discipline_id_disciplines"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["tournament_id"],
            ["tournaments.id"],
            name=op.f("fk_floor_stopped_entrants_tournament_id_tournaments"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_floor_stopped_entrants")),
        sa.UniqueConstraint(
            "discipline_id", "entrant_key", name=op.f("uq_floor_stopped_entrants_discipline_id")
        ),
    )
    with op.batch_alter_table("floor_stopped_entrants", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_floor_stopped_entrants_tournament_id"), ["tournament_id"], unique=False
        )


def downgrade() -> None:
    op.drop_table("floor_stopped_entrants")
