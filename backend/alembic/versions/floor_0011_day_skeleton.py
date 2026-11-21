"""the day skeleton: segments, lanes, their pistes and items; planned segments

Revision ID: floor_0011
Revises: floor_0010

Each stored day becomes a skeleton that plans as the day did (spec
floor-setup, Days stored before the skeleton; design add-day-skeleton D9):

- each stretch between breaks becomes a "Turnaj" segment with the stretch as
  its window, fixed at its length where a break follows (work may carry over
  only into time a segment already has), with no minimum where it is the
  day's last;
- each break becomes a fixed "Přestávka" segment;
- disciplines served by the same pistes form a lane, lanes only where those
  pistes are disjoint, else one lane on the union;
- finals "na konci dne" move to a "Finále" segment closing each day, finals
  "na konci turnaje" to one closing the last day;
- a sequence pin on a day without breaks splits the day into one segment per
  pinned discipline, in its order; on a day with breaks it is dropped, since
  per-discipline segments would stop work from carrying over a break.

Then piste→discipline serving, discipline days, breaks, sequence pins and the
finals parameter go. The downgrade recreates the old tables and column empty:
a skeleton is not folded back.
"""

import json
from collections.abc import Sequence
from datetime import time

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "floor_0011"
down_revision: str | Sequence[str] | None = "floor_0010"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ITEMS = ("pools", "elim", "finals")

segments_t = sa.table(
    "floor_segments",
    sa.column("id", sa.Integer),
    sa.column("day_id", sa.Integer),
    sa.column("ordinal", sa.Integer),
    sa.column("name", sa.String),
    sa.column("fixed_min", sa.Integer),
    sa.column("min_min", sa.Integer),
    sa.column("max_min", sa.Integer),
    sa.column("window_start", sa.Time),
    sa.column("window_end", sa.Time),
)
lanes_t = sa.table(
    "floor_segment_lanes",
    sa.column("id", sa.Integer),
    sa.column("segment_id", sa.Integer),
    sa.column("ordinal", sa.Integer),
    sa.column("name", sa.String),
)
lane_pistes_t = sa.table(
    "floor_lane_pistes",
    sa.column("lane_id", sa.Integer),
    sa.column("piste_id", sa.Integer),
    sa.column("reserve", sa.Boolean),
)
lane_items_t = sa.table(
    "floor_lane_items",
    sa.column("lane_id", sa.Integer),
    sa.column("discipline_id", sa.Integer),
    sa.column("item", sa.String),
)


def _create() -> None:
    op.create_table(
        "floor_segments",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("day_id", sa.Integer(), nullable=False),
        sa.Column("ordinal", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("fixed_min", sa.Integer(), nullable=True),
        sa.Column("min_min", sa.Integer(), nullable=True),
        sa.Column("max_min", sa.Integer(), nullable=True),
        sa.Column("window_start", sa.Time(), nullable=True),
        sa.Column("window_end", sa.Time(), nullable=True),
        sa.ForeignKeyConstraint(
            ["day_id"],
            ["floor_days.id"],
            name=op.f("fk_floor_segments_day_id_floor_days"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_floor_segments")),
    )
    op.create_index(op.f("ix_floor_segments_day_id"), "floor_segments", ["day_id"])
    op.create_table(
        "floor_segment_lanes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("segment_id", sa.Integer(), nullable=False),
        sa.Column("ordinal", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=80), nullable=True),
        sa.ForeignKeyConstraint(
            ["segment_id"],
            ["floor_segments.id"],
            name=op.f("fk_floor_segment_lanes_segment_id_floor_segments"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_floor_segment_lanes")),
    )
    op.create_index(
        op.f("ix_floor_segment_lanes_segment_id"), "floor_segment_lanes", ["segment_id"]
    )
    op.create_table(
        "floor_lane_pistes",
        sa.Column("lane_id", sa.Integer(), nullable=False),
        sa.Column("piste_id", sa.Integer(), nullable=False),
        sa.Column("reserve", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(
            ["lane_id"],
            ["floor_segment_lanes.id"],
            name=op.f("fk_floor_lane_pistes_lane_id_floor_segment_lanes"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["piste_id"],
            ["floor_pistes.id"],
            name=op.f("fk_floor_lane_pistes_piste_id_floor_pistes"),
        ),
        sa.PrimaryKeyConstraint("lane_id", "piste_id", name=op.f("pk_floor_lane_pistes")),
    )
    op.create_table(
        "floor_lane_items",
        sa.Column("lane_id", sa.Integer(), nullable=False),
        sa.Column("discipline_id", sa.Integer(), nullable=False),
        sa.Column("item", sa.String(length=8), nullable=False),
        sa.ForeignKeyConstraint(
            ["lane_id"],
            ["floor_segment_lanes.id"],
            name=op.f("fk_floor_lane_items_lane_id_floor_segment_lanes"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["discipline_id"],
            ["disciplines.id"],
            name=op.f("fk_floor_lane_items_discipline_id_disciplines"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "lane_id", "discipline_id", "item", name=op.f("pk_floor_lane_items")
        ),
    )
    op.create_table(
        "floor_plan_segments",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("plan_id", sa.Integer(), nullable=False),
        sa.Column("segment_id", sa.Integer(), nullable=True),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("lanes", sa.JSON(), nullable=False),
        sa.Column("has_items", sa.Boolean(), nullable=False),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("content_ends_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("shortfall", sa.Integer(), nullable=False),
        sa.Column("surplus", sa.Integer(), nullable=False),
        sa.Column("idle_before", sa.Integer(), nullable=False),
        sa.Column("bound", sa.String(length=8), nullable=True),
        sa.ForeignKeyConstraint(
            ["plan_id"],
            ["floor_plans.id"],
            name=op.f("fk_floor_plan_segments_plan_id_floor_plans"),
        ),
        sa.ForeignKeyConstraint(
            ["segment_id"],
            ["floor_segments.id"],
            name=op.f("fk_floor_plan_segments_segment_id_floor_segments"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_floor_plan_segments")),
    )
    op.create_index(op.f("ix_floor_plan_segments_plan_id"), "floor_plan_segments", ["plan_id"])


def _clock(value: object) -> int:
    """A stored TIME or "HH:MM[:SS]" string, as minutes."""
    if isinstance(value, time):
        return value.hour * 60 + value.minute
    hours, minutes = str(value).split(":")[:2]
    return int(hours) * 60 + int(minutes)


def _time(minutes: int) -> time:
    return time(minutes // 60, minutes % 60)


def _lanes(
    group: list[int], serving: dict[int, tuple[tuple[int, ...], tuple[int, ...]]]
) -> list[tuple[tuple[int, ...], tuple[int, ...], list[int]]]:
    """(regular, reserve, disciplines) per lane: one lane per set of serving
    pistes where those sets are disjoint, else one lane on the union."""
    groups: dict[tuple[tuple[int, ...], tuple[int, ...]], list[int]] = {}
    for d in group:
        groups.setdefault(serving.get(d, ((), ())), []).append(d)
    keys = list(groups)
    used = [set(r) | set(s) for r, s in keys]
    disjoint = all(used) and all(
        not (used[i] & used[j]) for i in range(len(used)) for j in range(i + 1, len(used))
    )
    if disjoint:
        return [(r, s, ds) for (r, s), ds in groups.items()]
    regular = tuple(sorted({p for r, _ in keys for p in r}))
    reserve = tuple(sorted({p for _, s in keys for p in s} - set(regular)))
    return [(regular, reserve, list(group))]


def _migrate_tournament(conn: sa.Connection, tid: int) -> None:
    days = conn.execute(
        sa.text(
            'SELECT id, date, start, "end", breaks FROM floor_days '
            "WHERE tournament_id = :t ORDER BY date"
        ),
        {"t": tid},
    ).all()
    settings = conn.execute(
        sa.text("SELECT params, multi_day FROM floor_settings WHERE tournament_id = :t"),
        {"t": tid},
    ).first()
    params = settings[0] if settings is not None else {}
    if isinstance(params, str):
        params = json.loads(params)
    finals = (params or {}).get("finals", "elimination")
    multi_day = bool(settings[1]) if settings is not None else False
    disciplines = conn.execute(
        sa.text(
            "SELECT d.id, d.name, f.takes_pools_from FROM disciplines d "
            "LEFT JOIN floor_formats f ON f.discipline_id = d.id "
            "WHERE d.tournament_id = :t ORDER BY d.ordinal, d.id"
        ),
        {"t": tid},
    ).all()
    names = {d[0]: d[1] for d in disciplines}
    takes = {d[0]: d[2] for d in disciplines}
    order = [d[0] for d in disciplines]
    stored_days = dict(
        conn.execute(
            sa.text(
                "SELECT dd.discipline_id, dd.day_id FROM floor_discipline_days dd "
                "JOIN floor_days fd ON fd.id = dd.day_id WHERE fd.tournament_id = :t"
            ),
            {"t": tid},
        )
        .tuples()
        .all()
    )
    serving_rows = conn.execute(
        sa.text(
            "SELECT pd.discipline_id, pd.piste_id, pd.reserve FROM floor_piste_disciplines pd "
            "JOIN floor_pistes p ON p.id = pd.piste_id WHERE p.tournament_id = :t "
            "ORDER BY p.ordinal"
        ),
        {"t": tid},
    ).all()
    regular_of: dict[int, list[int]] = {}
    reserve_of: dict[int, list[int]] = {}
    for discipline_id, piste_id, reserve in serving_rows:
        (reserve_of if reserve else regular_of).setdefault(discipline_id, []).append(piste_id)
    serving = {d: (tuple(regular_of.get(d, ())), tuple(reserve_of.get(d, ()))) for d in order}
    sequences: dict[str, list[int]] = {}
    for value in conn.execute(
        sa.text("SELECT value FROM floor_pins WHERE tournament_id = :t AND kind = 'sequence'"),
        {"t": tid},
    ).scalars():
        data = json.loads(value) if isinstance(value, str) else value
        listed = [int(d) for d in data.get("disciplines", []) if int(d) in names]
        sequences[str(data.get("day"))] = listed

    def held_on(day_id: int, first: bool) -> list[int]:
        if not multi_day:
            return order if first else []
        return [d for d in order if stored_days.get(d) == day_id]

    def items_of(d: int, kinds: Sequence[str]) -> list[str]:
        return [k for k in kinds if not (k == "pools" and takes.get(d) is not None)]

    def add_segment(
        day_id: int,
        ordinal: int,
        name: str,
        group: list[int],
        kinds: Sequence[str],
        *,
        fixed: int | None = None,
        window: tuple[int, int] | None = None,
    ) -> None:
        segment_id = conn.execute(
            sa.insert(segments_t)
            .values(
                day_id=day_id,
                ordinal=ordinal,
                name=name,
                fixed_min=fixed,
                min_min=None,
                max_min=None,
                window_start=_time(window[0]) if window else None,
                window_end=_time(window[1]) if window else None,
            )
            .returning(segments_t.c.id)
        ).scalar_one()
        if not group:
            return
        lanes = _lanes(group, serving)
        for number, (regular, reserve, ds) in enumerate(lanes, start=1):
            lane_id = conn.execute(
                sa.insert(lanes_t)
                .values(
                    segment_id=segment_id,
                    ordinal=number,
                    name=None if len(lanes) == 1 else f"Dráha {number}",
                )
                .returning(lanes_t.c.id)
            ).scalar_one()
            for piste in regular:
                conn.execute(
                    sa.insert(lane_pistes_t).values(lane_id=lane_id, piste_id=piste, reserve=False)
                )
            for piste in reserve:
                conn.execute(
                    sa.insert(lane_pistes_t).values(lane_id=lane_id, piste_id=piste, reserve=True)
                )
            for d in ds:
                for kind in items_of(d, kinds):
                    conn.execute(
                        sa.insert(lane_items_t).values(lane_id=lane_id, discipline_id=d, item=kind)
                    )

    kept = ITEMS if finals not in ("day", "tournament") else ("pools", "elim")
    for index, (day_id, when, start, end, breaks) in enumerate(days):
        on_day = held_on(day_id, index == 0)
        spans = sorted(
            (_clock(a), _clock(b))
            for a, b in (json.loads(breaks) if isinstance(breaks, str) else breaks or [])
        )
        edges = [_clock(start), *[t for span in spans for t in span], _clock(end)]
        # the day in order: stretches between breaks, and the breaks; a
        # stretch of no length (a break up to the day's end) is no segment
        pieces: list[tuple[str, int, int]] = []
        for number, (a, b) in enumerate(zip(edges[::2], edges[1::2], strict=True)):
            if b > a:
                pieces.append(("stretch", a, b))
            if number < len(spans):
                pieces.append(("break", *spans[number]))
        stretches = [p for p in pieces if p[0] == "stretch"]
        last_stretch = stretches[-1] if stretches else None
        pinned = sequences.get(str(when)) if not spans else None
        ordinal = 0
        number = 0
        for piece in pieces:
            kind, a, b = piece
            if kind == "break":
                ordinal += 1
                add_segment(day_id, ordinal, "Přestávka", [], (), fixed=b - a, window=(a, b))
                continue
            number += 1
            last = piece is last_stretch
            name = "Turnaj" if len(stretches) == 1 else f"Turnaj {number}"
            if pinned:
                rest = [d for d in on_day if d not in pinned]
                groups = [([d], names[d]) for d in pinned if d in on_day]
                if rest:
                    groups.append((rest, name))
            else:
                groups = [(on_day, name)]
            for group, label in groups:
                ordinal += 1
                add_segment(
                    day_id,
                    ordinal,
                    label,
                    group,
                    kept,
                    fixed=None if last and group else b - a,
                    window=(a, b),
                )
        closing: list[int] = []
        if finals == "day":
            closing = on_day
        elif finals == "tournament" and index == len(days) - 1:
            closing = order
        if closing:
            ordinal += 1
            add_segment(day_id, ordinal, "Finále", closing, ("finals",))

    if "finals" in (params or {}):
        kept_params = {k: v for k, v in params.items() if k != "finals"}
        conn.execute(
            sa.text("UPDATE floor_settings SET params = :p WHERE tournament_id = :t"),
            {"p": json.dumps(kept_params), "t": tid},
        )


def _migrate(conn: sa.Connection) -> None:
    tournaments = [
        row[0] for row in conn.execute(sa.text("SELECT DISTINCT tournament_id FROM floor_days"))
    ]
    for tid in tournaments:
        _migrate_tournament(conn, tid)
    conn.execute(sa.text("DELETE FROM floor_pins WHERE kind = 'sequence'"))


def upgrade() -> None:
    _create()
    _migrate(op.get_bind())
    op.drop_table("floor_piste_disciplines")
    op.drop_table("floor_discipline_days")
    with op.batch_alter_table("floor_days") as batch:
        batch.drop_column("breaks")


def downgrade() -> None:
    with op.batch_alter_table("floor_days") as batch:
        batch.add_column(sa.Column("breaks", sa.JSON(), nullable=False, server_default="[]"))
    op.create_table(
        "floor_discipline_days",
        sa.Column("discipline_id", sa.Integer(), nullable=False),
        sa.Column("day_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["discipline_id"],
            ["disciplines.id"],
            name=op.f("fk_floor_discipline_days_discipline_id_disciplines"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["day_id"],
            ["floor_days.id"],
            name=op.f("fk_floor_discipline_days_day_id_floor_days"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("discipline_id", name=op.f("pk_floor_discipline_days")),
    )
    op.create_table(
        "floor_piste_disciplines",
        sa.Column("piste_id", sa.Integer(), nullable=False),
        sa.Column("discipline_id", sa.Integer(), nullable=False),
        sa.Column("reserve", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(
            ["piste_id"],
            ["floor_pistes.id"],
            name=op.f("fk_floor_piste_disciplines_piste_id_floor_pistes"),
        ),
        sa.ForeignKeyConstraint(
            ["discipline_id"],
            ["disciplines.id"],
            name=op.f("fk_floor_piste_disciplines_discipline_id_disciplines"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "piste_id", "discipline_id", name=op.f("pk_floor_piste_disciplines")
        ),
    )
    op.drop_index(op.f("ix_floor_plan_segments_plan_id"), table_name="floor_plan_segments")
    op.drop_table("floor_plan_segments")
    op.drop_table("floor_lane_items")
    op.drop_table("floor_lane_pistes")
    op.drop_index(op.f("ix_floor_segment_lanes_segment_id"), table_name="floor_segment_lanes")
    op.drop_table("floor_segment_lanes")
    op.drop_index(op.f("ix_floor_segments_day_id"), table_name="floor_segments")
    op.drop_table("floor_segments")
