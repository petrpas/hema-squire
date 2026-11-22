"""finals pistes and finals referees

Revision ID: floor_0014
Revises: floor_0013

A piste may be marked for the finals, whatever the discipline, and an
official may be a discipline's finals referee (design
add-finals-pistes-referees D1). Both default to false, so nothing changes
until the organizer marks one.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "floor_0014"
down_revision: str | Sequence[str] | None = "floor_0013"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("floor_pistes") as batch:
        batch.add_column(
            sa.Column("finals", sa.Boolean(), nullable=False, server_default=sa.false())
        )
    with op.batch_alter_table("floor_official_disciplines") as batch:
        batch.add_column(
            sa.Column("finals", sa.Boolean(), nullable=False, server_default=sa.false())
        )


def downgrade() -> None:
    with op.batch_alter_table("floor_official_disciplines") as batch:
        batch.drop_column("finals")
    with op.batch_alter_table("floor_pistes") as batch:
        batch.drop_column("finals")
