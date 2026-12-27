"""where replies to a tournament's messages go

Revision ID: a6d2f8b4c1e9
Revises: c4e8a2f6d0b3
Create Date: 2026-12-27 12:00:00.000000

Adds `tournaments.contact_email`, null meaning the owner's account address, and
`pending_contact_emails`, one address per tournament awaiting confirmation from
its mailbox (spec tournament-contact-email). No backfill: every existing
tournament has the default from the empty column.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "a6d2f8b4c1e9"
down_revision: str | Sequence[str] | None = "c4e8a2f6d0b3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("tournaments", sa.Column("contact_email", sa.String(length=320), nullable=True))
    op.create_table(
        "pending_contact_emails",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "tournament_id",
            sa.Integer(),
            sa.ForeignKey("tournaments.id"),
            nullable=False,
            unique=True,
        ),
        sa.Column("new_email", sa.String(length=320), nullable=False),
        sa.Column("key_hash", sa.String(length=64), nullable=False, unique=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("pending_contact_emails")
    op.drop_column("tournaments", "contact_email")
