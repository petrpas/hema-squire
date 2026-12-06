"""exclusive pairs of individual disciplines, seeded men's x women's

Revision ID: f3a9c1e7b5d2
Revises: e2b6d8f0a4c7
Create Date: 2026-12-06 22:00:00.000000

Adds `discipline_exclusions`, one row per pair of individual disciplines a
fencer may not enter together, the lower id first (design
add-discipline-exclusivity D1).

Backfills every tournament with the seed a discipline gets at creation
(`exclusivity.opposed`): two individual disciplines of one tournament, one
weapon and one material, one men's and the other women's. One statement over a
self-join; no registration is read or written (design Migration Plan).
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "f3a9c1e7b5d2"
down_revision: str | Sequence[str] | None = "e2b6d8f0a4c7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# the pair as (min id, max id); `exclusivity.opposed` in SQL
BACKFILL = """
INSERT INTO discipline_exclusions (discipline_a_id, discipline_b_id)
SELECT
    CASE WHEN m.id < w.id THEN m.id ELSE w.id END,
    CASE WHEN m.id < w.id THEN w.id ELSE m.id END
FROM disciplines AS m
JOIN disciplines AS w
    ON w.tournament_id = m.tournament_id
    AND w.weapon = m.weapon
    AND w.material = m.material
WHERE m.kind = 'individual' AND w.kind = 'individual'
    AND m.gender = 'M' AND w.gender = 'W'
"""


def upgrade() -> None:
    op.create_table(
        "discipline_exclusions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("discipline_a_id", sa.Integer(), nullable=False),
        sa.Column("discipline_b_id", sa.Integer(), nullable=False),
        sa.CheckConstraint(
            "discipline_a_id < discipline_b_id",
            name=op.f("ck_discipline_exclusions_ordered_pair"),
        ),
        sa.ForeignKeyConstraint(
            ["discipline_a_id"],
            ["disciplines.id"],
            name="fk_discipline_exclusions_discipline_a_id_disciplines",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["discipline_b_id"],
            ["disciplines.id"],
            name="fk_discipline_exclusions_discipline_b_id_disciplines",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_discipline_exclusions"),
        sa.UniqueConstraint(
            "discipline_a_id",
            "discipline_b_id",
            name="uq_discipline_exclusions_discipline_a_id",
        ),
    )
    op.create_index(
        "ix_discipline_exclusions_discipline_b_id", "discipline_exclusions", ["discipline_b_id"]
    )
    op.execute(BACKFILL)


def downgrade() -> None:
    op.drop_index("ix_discipline_exclusions_discipline_b_id", table_name="discipline_exclusions")
    op.drop_table("discipline_exclusions")
