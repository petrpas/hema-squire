"""a ratings snapshot remembers which categories it asked

Revision ID: e2b6d8f0a4c7
Revises: d9e3a7c5b1f8
Create Date: 2026-12-06 21:00:00.000000

Adds `hr_rating_snapshots.codes`, the category keyword a snapshot read each
taxonomy code under, so a discipline added after the snapshot, or a code whose
keyword was overridden since, counts its fighters as not asked rather than as
asked and unrated (design check-qualification-criteria D2). Nullable and not
backfilled: an older snapshot answers from the codes it holds any rating for.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "e2b6d8f0a4c7"
down_revision: str | Sequence[str] | None = "d9e3a7c5b1f8"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("hr_rating_snapshots") as batch:
        batch.add_column(sa.Column("codes", sa.JSON(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("hr_rating_snapshots") as batch:
        batch.drop_column("codes")
