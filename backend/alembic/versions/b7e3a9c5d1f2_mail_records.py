"""what Squire wrote about a registration, kept for its organizer

Revision ID: b7e3a9c5d1f2
Revises: a6d2f8b4c1e9
Create Date: 2026-12-27 15:00:00.000000

Adds `mail_records` and `outgoing_mail.record_id` (specs mail-console and
outgoing-mail). No backfill: a finished message no longer has a body, so what
was sent before this has no record.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b7e3a9c5d1f2"
down_revision: str | Sequence[str] | None = "a6d2f8b4c1e9"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "mail_records",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("tournament_id", sa.Integer(), sa.ForeignKey("tournaments.id"), nullable=False),
        sa.Column("registration_id", sa.Integer(), sa.ForeignKey("registrations.id")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("recipient", sa.String(length=320), nullable=False),
        sa.Column("subject", sa.String(length=500), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("attachments", sa.JSON(), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True)),
        sa.Column("failed_at", sa.DateTime(timezone=True)),
        sa.Column("last_error", sa.String(length=1000)),
    )
    op.create_index("ix_mail_records_tournament_id", "mail_records", ["tournament_id"])
    op.create_index("ix_mail_records_registration_id", "mail_records", ["registration_id"])
    with op.batch_alter_table("outgoing_mail") as batch:
        batch.add_column(sa.Column("record_id", sa.Integer(), nullable=True))
        batch.create_foreign_key(
            "fk_outgoing_mail_record_id_mail_records", "mail_records", ["record_id"], ["id"]
        )
        batch.create_index("ix_outgoing_mail_record_id", ["record_id"])


def downgrade() -> None:
    with op.batch_alter_table("outgoing_mail") as batch:
        batch.drop_index("ix_outgoing_mail_record_id")
        batch.drop_constraint("fk_outgoing_mail_record_id_mail_records", type_="foreignkey")
        batch.drop_column("record_id")
    op.drop_table("mail_records")
