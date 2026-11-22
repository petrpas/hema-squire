"""a planned activity names its skeleton segment and lane

Revision ID: floor_0012
Revises: floor_0011

The Plan tab draws a variant on the skeleton's timeline and groups activities
by segment and lane (design add-plan-workbench D7). Versions stored before
keep NULL; the timeline then places them by their times and pistes.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "floor_0012"
down_revision: str | Sequence[str] | None = "floor_0011"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("floor_plan_activities") as batch:
        batch.add_column(sa.Column("segment_id", sa.Integer(), nullable=True))
        batch.add_column(sa.Column("lane", sa.Integer(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("floor_plan_activities") as batch:
        batch.drop_column("lane")
        batch.drop_column("segment_id")
