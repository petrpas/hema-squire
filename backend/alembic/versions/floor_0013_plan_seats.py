"""a plan version seats named officials on its activities

Revision ID: floor_0013
Revises: floor_0012

The planner seats referees while it places activities, and publishing makes
those seats the starting assignment (design add-referee-planning D6). Seats
are kept per activity, so a planned handover splits its block. Versions
stored before have none; their assignment starts empty, as before.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "floor_0013"
down_revision: str | Sequence[str] | None = "floor_0012"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "floor_plan_seats",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("plan_id", sa.Integer(), sa.ForeignKey("floor_plans.id"), nullable=False),
        sa.Column("activity_id", sa.String(80), nullable=False),
        sa.Column("slot", sa.Integer(), nullable=False),
        sa.Column(
            "official_id",
            sa.Integer(),
            sa.ForeignKey("floor_officials.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("reserve", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.create_index("ix_floor_plan_seats_plan_id", "floor_plan_seats", ["plan_id"])


def downgrade() -> None:
    op.drop_index("ix_floor_plan_seats_plan_id", table_name="floor_plan_seats")
    op.drop_table("floor_plan_seats")
