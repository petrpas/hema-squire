"""a draw keeps itself as drawn, and a pool its fencers' place in the snake

Revision ID: floor_0018
Revises: floor_0017

A pool's place and its fencers come apart, so two pools can swap, and a draw's
swaps can be taken back (design rework-floor-draw-screen, Migration Plan).
Unannounced draws are deleted: they keep no drawn layout to return to. An
announced draw counts as drawn as it stands now.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "floor_0018"
down_revision: str | Sequence[str] | None = "floor_0017"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

draws = sa.table(
    "floor_draws",
    sa.column("id", sa.Integer),
    sa.column("score", sa.JSON),
    sa.column("drawn_score", sa.JSON),
    sa.column("drawn", sa.JSON),
    sa.column("announced_at", sa.DateTime(timezone=True)),
)
pools = sa.table(
    "floor_pools",
    sa.column("id", sa.Integer),
    sa.column("draw_id", sa.Integer),
    sa.column("number", sa.Integer),
    sa.column("snake", sa.Integer),
)
members = sa.table(
    "floor_pool_members",
    sa.column("pool_id", sa.Integer),
    sa.column("entrant_key", sa.String),
    sa.column("ordinal", sa.Integer),
    sa.column("seed", sa.Integer),
)


def upgrade() -> None:
    conn = op.get_bind()
    unannounced = sa.select(draws.c.id).where(draws.c.announced_at.is_(None))
    their_pools = sa.select(pools.c.id).where(pools.c.draw_id.in_(unannounced))
    conn.execute(sa.delete(members).where(members.c.pool_id.in_(their_pools)))
    conn.execute(sa.delete(pools).where(pools.c.draw_id.in_(unannounced)))
    conn.execute(sa.delete(draws).where(draws.c.announced_at.is_(None)))

    with op.batch_alter_table("floor_pools") as batch:
        batch.add_column(sa.Column("snake", sa.Integer(), nullable=True))
    # until now a pool's number was its place in the snake, from 1
    conn.execute(sa.update(pools).values(snake=pools.c.number - 1))
    with op.batch_alter_table("floor_pools") as batch:
        batch.alter_column("snake", existing_type=sa.Integer(), nullable=False)

    with op.batch_alter_table("floor_draws") as batch:
        batch.add_column(sa.Column("drawn", sa.JSON(), nullable=True))
        batch.alter_column("previous_score", new_column_name="drawn_score", existing_type=sa.JSON())
    for draw_id, score in conn.execute(sa.select(draws.c.id, draws.c.score)).all():
        layout = [
            {
                "number": number,
                "snake": snake,
                "members": [
                    {"key": key, "seed": seed}
                    for key, seed in conn.execute(
                        sa.select(members.c.entrant_key, members.c.seed)
                        .where(members.c.pool_id == pool_id)
                        .order_by(members.c.ordinal)
                    )
                ],
            }
            for pool_id, number, snake in conn.execute(
                sa.select(pools.c.id, pools.c.number, pools.c.snake)
                .where(pools.c.draw_id == draw_id)
                .order_by(pools.c.number)
            ).all()
        ]
        conn.execute(
            sa.update(draws).where(draws.c.id == draw_id).values(drawn=layout, drawn_score=score)
        )
    with op.batch_alter_table("floor_draws") as batch:
        batch.alter_column("drawn", existing_type=sa.JSON(), nullable=False)
        batch.alter_column("drawn_score", existing_type=sa.JSON(), nullable=False)


def downgrade() -> None:
    with op.batch_alter_table("floor_draws") as batch:
        batch.alter_column(
            "drawn_score",
            new_column_name="previous_score",
            existing_type=sa.JSON(),
            nullable=True,
        )
        batch.drop_column("drawn")
    with op.batch_alter_table("floor_pools") as batch:
        batch.drop_column("snake")
