"""Personal access tokens, their grants and their record of writes

Revision ID: c4e8a2f6d0b3
Revises: b0a7d3e5c1f9
Create Date: 2026-12-20 18:00:00.000000

Adds `api_tokens` (the SHA-256 of a token, never the token), `api_token_grants`
(an area and a level, for every tournament when `tournament_id` is NULL) and
`api_token_activity` (the writes made with a token), design add-api-tokens D2.
No data: no token exists yet. Rollback is dropping the three tables, which
nothing else refers to.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c4e8a2f6d0b3"
down_revision: str | Sequence[str] | None = "b0a7d3e5c1f9"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _fk(table: str, column: str, target: str, ondelete: str) -> sa.ForeignKeyConstraint:
    return sa.ForeignKeyConstraint(
        [column],
        [f"{target}.id"],
        name=f"fk_{table}_{column}_{target}",
        ondelete=ondelete,
    )


def upgrade() -> None:
    op.create_table(
        "api_tokens",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("fencer_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("hint", sa.String(length=4), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True),
        _fk("api_tokens", "fencer_id", "fencers", "CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_api_tokens"),
        sa.UniqueConstraint("token_hash", name="uq_api_tokens_token_hash"),
    )
    op.create_index("ix_api_tokens_fencer_id", "api_tokens", ["fencer_id"])
    op.create_table(
        "api_token_grants",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("token_id", sa.Integer(), nullable=False),
        sa.Column("tournament_id", sa.Integer(), nullable=True),
        sa.Column("area", sa.String(length=10), nullable=False),
        sa.Column("level", sa.String(length=10), nullable=False),
        _fk("api_token_grants", "token_id", "api_tokens", "CASCADE"),
        _fk("api_token_grants", "tournament_id", "tournaments", "CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_api_token_grants"),
        sa.UniqueConstraint(
            "token_id",
            "tournament_id",
            "area",
            name="uq_api_token_grants_token_tournament_area",
        ),
    )
    op.create_table(
        "api_token_activity",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("token_id", sa.Integer(), nullable=False),
        sa.Column("tournament_id", sa.Integer(), nullable=True),
        sa.Column("method", sa.String(length=10), nullable=False),
        sa.Column("path", sa.String(length=300), nullable=False),
        sa.Column("status", sa.Integer(), nullable=False),
        sa.Column("at", sa.DateTime(timezone=True), nullable=False),
        _fk("api_token_activity", "token_id", "api_tokens", "CASCADE"),
        _fk("api_token_activity", "tournament_id", "tournaments", "SET NULL"),
        sa.PrimaryKeyConstraint("id", name="pk_api_token_activity"),
    )
    op.create_index("ix_api_token_activity_token_id", "api_token_activity", ["token_id"])


def downgrade() -> None:
    op.drop_index("ix_api_token_activity_token_id", table_name="api_token_activity")
    op.drop_table("api_token_activity")
    op.drop_table("api_token_grants")
    op.drop_index("ix_api_tokens_fencer_id", table_name="api_tokens")
    op.drop_table("api_tokens")
