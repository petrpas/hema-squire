"""what was read from a photo of a pool sheet

Revision ID: floor_0021
Revises: floor_0020

One reading a pool, until an organizer confirms or discards it (design
read-sheet-photo D7).
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "floor_0021"
down_revision: str | Sequence[str] | None = "floor_0020"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "floor_sheet_readings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("pool_id", sa.Integer(), nullable=False),
        sa.Column("token", sa.String(length=32), nullable=False),
        sa.Column("state", sa.String(length=8), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("bouts", sa.JSON(), nullable=False),
        sa.ForeignKeyConstraint(
            ["pool_id"],
            ["floor_pools.id"],
            name=op.f("fk_floor_sheet_readings_pool_id_floor_pools"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_floor_sheet_readings")),
        sa.UniqueConstraint("pool_id", name=op.f("uq_floor_sheet_readings_pool_id")),
    )


def downgrade() -> None:
    op.drop_table("floor_sheet_readings")
