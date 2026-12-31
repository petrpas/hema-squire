"""an elimination bout's piste is read from the plan

Revision ID: floor_0022
Revises: floor_0021

The published plan answers it by the bout's place in the bracket (design
fix-bracket-pistes-and-standing D4). The downgrade brings the column back
empty: what it held could be another bout's piste.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "floor_0022"
down_revision: str | Sequence[str] | None = "floor_0021"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("floor_bouts", schema=None) as batch_op:
        batch_op.drop_column("piste_id")


def downgrade() -> None:
    with op.batch_alter_table("floor_bouts", schema=None) as batch_op:
        batch_op.add_column(sa.Column("piste_id", sa.Integer(), nullable=True))
