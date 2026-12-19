"""Board: sources of a discipline's standing, and its publications

Revision ID: b0a7d3e5c1f9
Revises: f3a9c1e7b5d2
Create Date: 2026-12-19 20:00:00.000000

Adds `board_sources`, the frozen rows each source loaded into Board brought,
kept when a later one supersedes them, and `board_publication`, one row per
publication of a discipline's standing, stamped rather than deleted when it is
withdrawn (design add-board D2, D8). No data: no tournament has a Board yet.
Board's rules are rows of `rules` under phase `board`, which needs no schema.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b0a7d3e5c1f9"
down_revision: str | Sequence[str] | None = "f3a9c1e7b5d2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _fk(table: str, column: str, target: str) -> sa.ForeignKeyConstraint:
    return sa.ForeignKeyConstraint([column], [f"{target}.id"], name=f"fk_{table}_{column}_{target}")


def upgrade() -> None:
    op.create_table(
        "board_sources",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("tournament_id", sa.Integer(), nullable=False),
        sa.Column("discipline_id", sa.Integer(), nullable=False),
        sa.Column("layer", sa.String(length=20), nullable=False),
        sa.Column("kind", sa.String(length=20), nullable=False),
        sa.Column("label", sa.String(length=200), nullable=False),
        sa.Column("rows", sa.JSON(), nullable=False),
        sa.Column("roles", sa.JSON(), nullable=False),
        sa.Column("loaded_by", sa.Integer(), nullable=False),
        sa.Column(
            "loaded_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.Column("superseded_at", sa.DateTime(timezone=True), nullable=True),
        _fk("board_sources", "tournament_id", "tournaments"),
        _fk("board_sources", "discipline_id", "disciplines"),
        _fk("board_sources", "loaded_by", "fencers"),
        sa.PrimaryKeyConstraint("id", name="pk_board_sources"),
    )
    op.create_index(
        "ix_board_sources_tournament_id_discipline_id",
        "board_sources",
        ["tournament_id", "discipline_id"],
    )
    op.create_table(
        "board_publication",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("tournament_id", sa.Integer(), nullable=False),
        sa.Column("discipline_id", sa.Integer(), nullable=False),
        sa.Column("published_by", sa.Integer(), nullable=False),
        sa.Column(
            "published_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.Column("withdrawn_by", sa.Integer(), nullable=True),
        sa.Column("withdrawn_at", sa.DateTime(timezone=True), nullable=True),
        _fk("board_publication", "tournament_id", "tournaments"),
        _fk("board_publication", "discipline_id", "disciplines"),
        _fk("board_publication", "published_by", "fencers"),
        _fk("board_publication", "withdrawn_by", "fencers"),
        sa.PrimaryKeyConstraint("id", name="pk_board_publication"),
    )
    op.create_index(
        "ix_board_publication_tournament_id_discipline_id",
        "board_publication",
        ["tournament_id", "discipline_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_board_publication_tournament_id_discipline_id", table_name="board_publication"
    )
    op.drop_table("board_publication")
    op.drop_index("ix_board_sources_tournament_id_discipline_id", table_name="board_sources")
    op.drop_table("board_sources")
    op.execute(
        "DELETE FROM rule_journal WHERE rule_id IN (SELECT id FROM rules WHERE phase = 'board')"
    )
    op.execute("DELETE FROM rules WHERE phase = 'board'")
