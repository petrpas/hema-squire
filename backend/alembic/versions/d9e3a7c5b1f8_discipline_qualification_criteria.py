"""a discipline's qualification criteria and the feature that shows them

Revision ID: d9e3a7c5b1f8
Revises: c4d8e2a6f1b3
Create Date: 2026-12-06 18:00:00.000000

Adds `discipline_criteria`, one row per condition a discipline states, in the
organizer's order (design add-qualification-criteria D1). A CHECK ties the
columns to the kind: a HEMA Ratings condition has a bound and a threshold and no
text, a free-text one the reverse.

Adds `tournaments.feature_qualification`, the fourth feature, which decides
whether those conditions are in force at all (design D5). Off everywhere: no
tournament can carry a condition before this revision, so there is nothing to
derive it from. Nothing is backfilled.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "d9e3a7c5b1f8"
down_revision: str | Sequence[str] | None = "c4d8e2a6f1b3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

KIND_COLUMNS = (
    "(kind IN ('hr_rating', 'hr_rank')"
    " AND bound IS NOT NULL AND threshold IS NOT NULL AND text IS NULL)"
    " OR (kind = 'text' AND bound IS NULL AND threshold IS NULL AND text IS NOT NULL)"
)


def upgrade() -> None:
    op.create_table(
        "discipline_criteria",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("discipline_id", sa.Integer(), nullable=False),
        sa.Column("ordinal", sa.Integer(), nullable=False),
        sa.Column("kind", sa.String(length=20), nullable=False),
        sa.Column("bound", sa.String(length=10), nullable=True),
        sa.Column("threshold", sa.Integer(), nullable=True),
        sa.Column("text", sa.String(length=200), nullable=True),
        sa.CheckConstraint(KIND_COLUMNS, name=op.f("ck_discipline_criteria_kind_columns")),
        sa.ForeignKeyConstraint(
            ["discipline_id"],
            ["disciplines.id"],
            name="fk_discipline_criteria_discipline_id_disciplines",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_discipline_criteria"),
    )
    op.create_index(
        "ix_discipline_criteria_discipline_id", "discipline_criteria", ["discipline_id"]
    )
    with op.batch_alter_table("tournaments", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column(
                "feature_qualification",
                sa.Boolean(),
                nullable=False,
                server_default=sa.false(),
            )
        )


def downgrade() -> None:
    with op.batch_alter_table("tournaments", schema=None) as batch_op:
        batch_op.drop_column("feature_qualification")
    op.drop_index("ix_discipline_criteria_discipline_id", table_name="discipline_criteria")
    op.drop_table("discipline_criteria")
