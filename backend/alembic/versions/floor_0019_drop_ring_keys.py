"""the piste screens go, and their keys with them

Revision ID: floor_0019
Revises: floor_0018

Pools are fenced from paper sheets (owner decision 2026-12-30, change
print-pool-sheets). A separate revision rather than an edit of floor_0004,
which development databases already carry. The downgrade restores the table
empty: the links it held stay dead.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "floor_0019"
down_revision: str | Sequence[str] | None = "floor_0018"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("floor_ring_keys", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_floor_ring_keys_tournament_id"))
        batch_op.drop_index(batch_op.f("ix_floor_ring_keys_piste_id"))

    op.drop_table("floor_ring_keys")


def downgrade() -> None:
    op.create_table(
        "floor_ring_keys",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("tournament_id", sa.Integer(), nullable=False),
        sa.Column("piste_id", sa.Integer(), nullable=False),
        sa.Column("key_hash", sa.String(length=64), nullable=False),
        sa.Column("issued_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["piste_id"], ["floor_pistes.id"], name=op.f("fk_floor_ring_keys_piste_id_floor_pistes")
        ),
        sa.ForeignKeyConstraint(
            ["tournament_id"],
            ["tournaments.id"],
            name=op.f("fk_floor_ring_keys_tournament_id_tournaments"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_floor_ring_keys")),
        sa.UniqueConstraint("key_hash", name=op.f("uq_floor_ring_keys_key_hash")),
    )
    with op.batch_alter_table("floor_ring_keys", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_floor_ring_keys_piste_id"), ["piste_id"], unique=False)
        batch_op.create_index(
            batch_op.f("ix_floor_ring_keys_tournament_id"), ["tournament_id"], unique=False
        )
