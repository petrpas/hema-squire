"""main referee per discipline, fencing referees as a scope tick

Revision ID: floor_0015
Revises: floor_0014

An official is main per discipline rather than as a person (design
refresh-floor-setup D2): each discipline row takes the person's value, and a
finals row is main whatever it was. "Šermující rozhodčí" is a new scope tick,
turned on only where some official already has a "Šermuje jako" link, so
stored plans read as before.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "floor_0015"
down_revision: str | Sequence[str] | None = "floor_0014"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("floor_official_disciplines") as batch:
        batch.add_column(sa.Column("main", sa.Boolean(), nullable=False, server_default=sa.true()))
    op.execute(
        """
        UPDATE floor_official_disciplines
        SET main = (
            finals OR (
                SELECT o.main FROM floor_officials o
                WHERE o.id = floor_official_disciplines.official_id
            )
        )
        """
    )
    with op.batch_alter_table("floor_officials") as batch:
        batch.drop_column("main")
    with op.batch_alter_table("floor_settings") as batch:
        batch.add_column(
            sa.Column("fencing_referees", sa.Boolean(), nullable=False, server_default=sa.false())
        )
    op.execute(
        """
        UPDATE floor_settings
        SET fencing_referees = EXISTS (
            SELECT 1 FROM floor_officials o
            WHERE o.tournament_id = floor_settings.tournament_id
              AND o.person_key IS NOT NULL
        )
        """
    )


def downgrade() -> None:
    with op.batch_alter_table("floor_settings") as batch:
        batch.drop_column("fencing_referees")
    with op.batch_alter_table("floor_officials") as batch:
        batch.add_column(sa.Column("main", sa.Boolean(), nullable=False, server_default=sa.true()))
    # a person is main where they were main in any discipline
    op.execute(
        """
        UPDATE floor_officials
        SET main = EXISTS (
            SELECT 1 FROM floor_official_disciplines d
            WHERE d.official_id = floor_officials.id AND d.main
        ) OR NOT EXISTS (
            SELECT 1 FROM floor_official_disciplines d
            WHERE d.official_id = floor_officials.id
        )
        """
    )
    with op.batch_alter_table("floor_official_disciplines") as batch:
        batch.drop_column("main")
